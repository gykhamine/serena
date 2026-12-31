"""file_server — échange de fichiers avec un téléphone ou un autre PC (remplace le Bluetooth) : envoi et téléchargement."""
import json, shutil, subprocess, tempfile, threading
import os
import signal
import sys
import time
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio

from ...erreurs import signaler_erreur
from ...project_update_server import apply_update, examiner_update, signaler_ecriture
from ... import authors, creation_projets, deploy_hub, git_support, maj_choix, serena_update, serveurs_projet, venv_projet, double_facteur
from ..serena_update_dialog import redemarrer_serena
from ... import i18n
from ...i18n import t, tf
from urllib.parse import quote
from ...canal import Canal
from .. import mini_services, super_admin
from ... import annonce
from ... import journal_fichier
from ...page_hub import PageHub
from ...page_ia import PageIA
from ...serveur_fichiers.page_blackops import PageBlackOps, PageAgentGy, PageServeursDjango
from ...plugin_api_server import acces_interne
from ... import certificat_ssl
from ...serveur_fichiers import suppression_permise, code_valide, ServeurDepot, _origine_zip, TEXTES, PORT, LOGO, chemins_certificat, contexte_tls, dossier_personnel, telechargements, ZONES, lister, preparer_partage, ajouter_au_bac, exporter_projet, lire_etat, ecrire_etat, nouveau_code, synchroniser_git, HORS_LIGNE, _png_qr
from ...config import set_margins, enable_window_controls, get_graphical_session_user, work_subdir
from ...database import save_config, get_recent_projects, get_recent_projects_full, delete_recent_project
from ...ui_icons import tab_label_box
from ..plugin_loader import get_plugins_dir
from .. import super_admin, tor_hidden_service_dialog as tor
from ...serveur_fichiers.relais import DECALAGE
from ...serveur_fichiers.page_llama import PageLlama
from .. import super_admin
from ... import agentgy, blackops

_SERVICE_ONION = "serveur_fichiers"
# (application, module qui la gère, service Tor, nom affiché, chemin de l'adresse)
_PORTES = (("agentgy", agentgy, "agent_gy", "Agent GY", "/"), ("blackops", blackops, "black_ops", "Black Ops", "/v1"))
def _ports_relais(port: int) -> list:
    """Ports des relais ; ceux qui se suivent (serveurs Django) forment une plage : une seule règle de pare-feu."""
    django = sorted(port + d for n, d in DECALAGE.items() if n.startswith("django"))
    return [port + DECALAGE["agentgy"], f"{django[0]}-{django[-1]}"]


_VERROU_PORTES = threading.Lock()      # Tor redémarre à chaque ajout : une porte à la fois

_OUVRIR_FIREWALLD = """firewall-cmd --state >/dev/null 2>&1 || exit 3
zones=$(firewall-cmd --get-active-zones | grep -v '^[[:space:]]' | awk '{{print $1}}')
[ -n "$zones" ] || zones=$(firewall-cmd --get-default-zone)
for z in $zones; do
  firewall-cmd -q --zone="$z" --query-port={port}/tcp && continue
  firewall-cmd -q --zone="$z" --add-port={port}/tcp && firewall-cmd -q --permanent --zone="$z" --add-port={port}/tcp && echo "$z"
done"""


_CHOIX = {"dossier": ("telechargements", "personnel", "projet"), "protocole": ("http", "https"),
          "acces": ("local", "public")}


_MASQUE = "******"


def _k(cle):
    return t("serveur_fichiers:" + cle)


def _fichier_etat() -> Path:
    return work_subdir("conf") / "serveur_fichiers_etat.json"


def _fichier_demarrage() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "autostart" / "gscode-serveur-fichiers.desktop"


def _demarrage_session(actif: bool):
    """Ouvre Serena à l'ouverture de la session tant que le serveur de fichiers est allumé (il est alors repris, Tor compris)."""
    fichier = _fichier_demarrage()
    if not actif:
        fichier.unlink(missing_ok=True)
        return
    paquet = Path(__file__).resolve().parents[2]
    python = sys.executable.replace("%", "%%")
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text("[Desktop Entry]\nType=Application\nName=Serena (serveur de fichiers)\n"
                       f'Exec="{python}" -m {paquet.name}.app\nPath={paquet.parent}\nTerminal=false\n', encoding="utf-8")


def _preparer_tor_au_besoin():
    """Tor installé, lancé et activé au démarrage de la machine ; déjà le cas = rien à faire (ni mot de passe ni redémarrage)."""
    def etat(verbe):
        return subprocess.run(["systemctl", verbe, "tor"], capture_output=True, text=True, timeout=10).stdout.strip()
    if shutil.which("tor") and etat("is-active") == "active" and etat("is-enabled") == "enabled":
        return
    from ... import automation
    automation._preparer_tor()


def _fichier_2fa() -> Path:
    return work_subdir("conf") / "serveur_fichiers_2fa.json"


def _config_2fa() -> dict:
    return lire_etat(_fichier_2fa())


def _source_serena(cfg):
    """(dépôt, branche, cible) si la mise à jour de Serena est réglée sur un dépôt Git, sinon None."""
    depot = (cfg.get("serena_update_repo") or "").strip()
    if cfg.get("serena_update_source") != "git" or not depot:
        return None
    return depot, (cfg.get("serena_update_branch") or "").strip(), (cfg.get("serena_update_cible") or "").strip() or serena_update.INSTALL_DIR


def _dossiers_partage() -> dict:
    """<dossier de travail>/exports/serveur_fichiers/{projets,bac}."""
    return {z: work_subdir("exports", "serveur_fichiers", z) for z in ZONES}


def _utilisateur() -> dict:
    """Utilisateur de la session d'après « Mon profil » : nom, profession, photo ; au minimum le compte. Pas de biographie."""
    p = authors.charger()
    return {"nom": authors.nom_complet(p), "profession": p.get("profession", "").strip(), "compte": authors.identifiant(),
            "prenom": p.get("prenom", "").strip(),
            "photo": p.get("photo", "")}


def _sur_principal(fonction):
    """Exécute `fonction` sur le fil GTK depuis un fil du serveur web et renvoie son résultat."""
    if threading.current_thread() is threading.main_thread():
        return fonction()
    fini, boite = threading.Event(), {}

    def executer():
        try:
            boite["valeur"] = fonction()
        except Exception as exc:
            boite["erreur"] = exc
        finally:
            fini.set()
        return False

    GLib.idle_add(executer)
    if not fini.wait(30):
        raise OSError("GTK")
    if "erreur" in boite:
        raise boite["erreur"]
    return boite.get("valeur")


class FileServerMixin:
    """Méthodes de ControlPanel : serveur de fichiers (activer / arrêter, dossier de destination, pare-feu)."""

    _depot = None
    _depot_parefeu = None      # ("firewalld", [zones]) ou ("ufw", []) : seulement ce que NOUS avons ouvert
    _depot_demarrage = False

    _depot_ui = None
    _depot_dialog = None
    _depot_montrer = False      # démarrage : ramener la page devant dès que le serveur est prêt
    _depot_export = False      # un export de projet est en cours
    _depot_qr_cache: dict = {}  # contenu → image PNG
    _depot_onion = ""          # URL .onion du serveur, tant qu'il est exposé sur Tor
    _depot_tor_voulu = False   # exposer dès que le serveur est prêt
    _depot_tor_essais = 0      # tentatives après un échec

    def _build_file_server_section(self):
        sep = Gtk.Separator(); sep.set_margin_top(8); sep.set_margin_bottom(4); self.append(sep)
        titre = Gtk.Label(label=_k("section"), xalign=0); titre.add_css_class("control-section-title"); self.append(titre)
        self._add_custom_service_row("serveur_fichiers", _k("service"), self._run_file_server_start, self._run_file_server_stop)
        panneau = Gtk.Button(); panneau.set_child(tab_label_box("view-grid-symbolic", _k("panneau")))
        panneau.connect("clicked", self._open_file_server_window); self.append(panneau)
        self._add_custom_service_row("serveur_fichiers_tor", _k("tor_service"), self._run_file_server_tor_start, self._run_file_server_tor_stop)

    def _depot_reglage(self, cle) -> str:
        v = self.get_config().get("serveur_fichiers_" + cle)
        return v if v in _CHOIX[cle] else _CHOIX[cle][0]

    def _open_file_server_window(self, *_):
        self._term_armed = 0.0      # la fenêtre reste au premier plan (pas de retour au terminal)
        dialog = Gtk.Dialog(title=_k("section"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(980, 640)   # assez large pour les QR côte à côte
        enable_window_controls(dialog, _k("section"))
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(boite, 16)
        haut = Gtk.CenterBox()
        relancer = Gtk.Button(halign=Gtk.Align.START, valign=Gtk.Align.START)
        relancer.set_child(tab_label_box("view-refresh-symbolic", _k("redemarrer")))
        relancer.connect("clicked", self._run_file_server_restart)
        haut.set_start_widget(relancer)
        marque = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        if LOGO.is_file():
            logo = Gtk.Image.new_from_file(str(LOGO)); logo.set_pixel_size(48); marque.append(logo)
            logo.add_css_class("serena-logo")
        nom = Gtk.Label(label="Serena"); nom.add_css_class("title-2"); nom.add_css_class("serena-nom"); marque.append(nom)
        haut.set_center_widget(marque)
        boite.append(haut)
        ui = {}
        onglets, pages = Gtk.Notebook(vexpand=True, hexpand=True), {}
        self._depot_onglets = onglets
        for cle in ("qr", "serveur", "partage"):      # QR codes en premier
            pages[cle] = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            set_margins(pages[cle], 12)
            defil = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
            defil.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            defil.set_child(pages[cle])
            onglets.append_page(defil, Gtk.Label(label=_k("onglet_" + cle)))
        entete, boite = boite, pages["serveur"]
        for cle, choix in _CHOIX.items():
            boite.append(Gtk.Label(label=_k(cle), xalign=0))
            dd = Gtk.DropDown.new_from_strings([_k(c) for c in choix])
            actuel = self._depot_reglage(cle)
            dd.set_selected(choix.index(actuel) if actuel in choix else 0)
            dd.connect("notify::selected", lambda w, _p, c=cle, v=choix: self._depot_choisir(c, v[w.get_selected()]))
            boite.append(dd)
            ui[cle] = dd
        ui["avis"] = Gtk.Label(label=_k("avis_public"), wrap=True, xalign=0)
        boite.append(ui["avis"])
        rangee = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, homogeneous=True)
        rangee._gy_no_reflow = True
        for nom, icone, action, classe in (("demarrer", "media-playback-start-symbolic", self._run_file_server_start, "suggested-action"),
                                           ("eteindre", "media-playback-stop-symbolic", self._run_file_server_stop, "destructive-action")):
            btn = Gtk.Button(); btn.set_child(tab_label_box(icone, _k(nom))); btn.add_css_class(classe)
            btn.connect("clicked", action)
            rangee.append(btn)
            ui[nom] = btn
        boite.append(rangee)
        reinit = Gtk.Button(); reinit.set_child(tab_label_box("view-refresh-symbolic", _k("reinit_code")))
        reinit.connect("clicked", self._depot_reinitialiser_code); boite.append(reinit)
        saisie = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=_k("code_nouveau"))
        saisie.connect("activate", self._depot_changer_code); boite.append(saisie)
        garder = Gtk.Button(label=_k("code_enregistrer"))
        garder.connect("clicked", lambda _b, e=saisie: self._depot_changer_code(e)); boite.append(garder)
        champ = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=_k("code_admin_nouveau"))
        champ.connect("activate", self._depot_changer_code_admin); boite.append(champ)
        valider = Gtk.Button(label=_k("code_admin_enregistrer"))
        valider.connect("clicked", lambda *_: self._depot_changer_code_admin(champ)); boite.append(valider)
        self._depot_section_2fa(boite)
        boite = pages["qr"]
        self._depot_section_qr(boite, ui, "code", "adresse", "onion", "admin")      # côte à côte, connexion en premier
        ui["voir"] = Gtk.ToggleButton()      # codes et leurs QR masqués tant qu'on ne les demande pas (capture d'écran)
        ui["voir"].connect("toggled", lambda *_: self._depot_afficher())
        ui["voir"].connect("unmap", lambda b: b.set_active(False))      # fenêtre réduite ou fermée : de nouveau masqués
        boite.append(ui["voir"])
        ui["info"] = Gtk.Label(wrap=True, selectable=True, justify=Gtk.Justification.CENTER)
        boite.append(ui["info"])
        self._depot_section_partage(dialog, pages["partage"], ui)
        entete.append(onglets)
        dialog.get_content_area().append(entete)
        self._depot_ui = ui
        self._depot_afficher()
        self._depot_lister()
        self._depot_dialog = dialog
        dialog.present()

        def suivre():
            if self._depot_dialog is not dialog or not dialog.get_mapped():
                return False
            self._depot_afficher()      # adresse IP changée : QR refaits
            return True
        GLib.timeout_add_seconds(5, suivre)

    def _depot_section_qr(self, boite, ui, *noms):
        """QR codes côte à côte (retour à la ligne seulement si la fenêtre est étroite), remplis par _depot_afficher."""
        rangee = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, min_children_per_line=2, max_children_per_line=len(noms),
                             column_spacing=8, row_spacing=8, halign=Gtk.Align.CENTER, hexpand=True)
        for nom in noms:
            case = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            ui["titre_qr_" + nom] = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=22)
            ui["qr_" + nom] = Gtk.Picture(); ui["qr_" + nom].set_size_request(220, 220); ui["qr_" + nom].set_halign(Gtk.Align.CENTER)
            case.append(ui["titre_qr_" + nom]); case.append(ui["qr_" + nom])
            rangee.append(case)
            ui["case_qr_" + nom] = case.get_parent()
        boite.append(rangee)

    def _depot_image_qr(self, donnees: str):
        """PNG du QR, gardé en cache : la fenêtre est rafraîchie souvent."""
        image = self._depot_qr_cache.get(donnees)
        if not image or not os.path.isfile(image):
            try:
                image = _png_qr(donnees)
            except Exception:
                signaler_erreur(); image = None
            if image:
                self._depot_qr_cache[donnees] = image
        return image

    def _depot_section_2fa(self, boite):
        cfg = _config_2fa()
        cadre = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        actif = Gtk.CheckButton(label=_k("f2a_actif")); actif.set_active(bool(cfg.get("actif"))); cadre.append(actif)
        canaux = ("sms", "email")
        canal = Gtk.DropDown.new_from_strings([_k("f2a_sms"), _k("f2a_email")])
        canal.set_selected(canaux.index(cfg.get("canal", "sms"))); cadre.append(canal)
        if not double_facteur.modem_disponible():
            cadre.append(Gtk.Label(label=_k("f2a_sans_modem"), wrap=True, xalign=0))
        champs = {}
        for cle in ("numero", "ussd", "email", "smtp_hote", "smtp_port", "smtp_user", "smtp_mdp"):
            cadre.append(Gtk.Label(label=_k("f2a_" + cle), xalign=0))
            champ = Gtk.PasswordEntry(show_peek_icon=True) if cle == "smtp_mdp" else Gtk.Entry()
            champ.set_text(str(cfg.get(cle, ""))); cadre.append(champ)
            champs[cle] = champ

        def saisie():
            return {"canal": canaux[canal.get_selected()], **{k: c.get_text().strip() for k, c in champs.items()}}

        def enregistrer(*_):
            neuf = saisie()
            neuf["actif"] = actif.get_active()
            if neuf["actif"] and not double_facteur.complet(neuf):
                self.show_toast(_k("f2a_incomplet")); return
            try:
                ecrire_etat(_fichier_2fa(), **neuf)
                self.show_toast(_k("f2a_enregistre"))
            except OSError as exc:
                self.show_toast(tf("serveur_fichiers:erreur", exc))

        def essayer(*_):
            essai = saisie()
            if not double_facteur.complet(essai):
                self.show_toast(_k("f2a_incomplet")); return

            def travail():
                try:
                    double_facteur.envoyer(essai, "Serena : 000000", "000000")
                    GLib.idle_add(self.show_toast, _k("f2a_envoye"))
                except Exception as exc:
                    GLib.idle_add(self._depot_signaler, exc)
            threading.Thread(target=travail, daemon=True).start()

        for nom, action in (("f2a_enregistrer", enregistrer), ("f2a_essai", essayer)):
            bouton = Gtk.Button(label=_k(nom)); bouton.connect("clicked", action); cadre.append(bouton)
        depliant = Gtk.Expander(label=_k("f2a_titre")); depliant.set_child(cadre); boite.append(depliant)

    # ── À télécharger : projets exportés en ZIP et fichiers du bac ──────────
    def _depot_section_partage(self, dialog, boite, ui):
        boite.append(Gtk.Separator())
        titre = Gtk.Label(label=_k("partage"), xalign=0); titre.add_css_class("control-section-title"); boite.append(titre)

        projets = self._depot_projets()
        ui["projet_choix"] = Gtk.DropDown.new_from_strings([f"{p.name}  —  {p.parent}" for p in projets] or [_k("aucun_projet")])
        ui["projet_choix"].set_sensitive(bool(projets))
        boite.append(ui["projet_choix"])
        ui["exporter"] = Gtk.Button()
        ui["exporter"].set_child(tab_label_box("package-x-generic-symbolic", _k("exporter")))
        ui["exporter"].set_sensitive(bool(projets) and not self._depot_export)
        ui["exporter"].connect("clicked", lambda *_: self._depot_exporter(projets[ui["projet_choix"].get_selected()]))
        boite.append(ui["exporter"])

        ajouter = Gtk.Button()
        ajouter.set_child(tab_label_box("list-add-symbolic", _k("ajouter_bac")))
        ajouter.connect("clicked", lambda *_: self._depot_choisir_fichiers(dialog))
        boite.append(ajouter)

        for zone in ZONES:
            boite.append(Gtk.Label(label=_k("page_" + zone), xalign=0))
            ui["liste_" + zone] = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            boite.append(ui["liste_" + zone])

    def _depot_projets(self) -> list:
        """Projet actif en premier, puis les projets déjà ouverts."""
        chemins = [self.get_project_root()] + list(get_recent_projects(self.get_config()))
        return list(dict.fromkeys(Path(c).resolve() for c in chemins if c and Path(c).is_dir()))

    def _depot_lister(self):
        """Remplit les listes de la fenêtre avec ce que l'autre appareil peut télécharger."""
        ui = self._depot_ui
        if not ui:
            return False
        if self._depot:
            self._depot.exposer_projets(attente=5)
        racine = work_subdir("projects").resolve()
        for zone, dossier in _dossiers_partage().items():
            cadre = ui["liste_" + zone]
            while (enfant := cadre.get_first_child()) is not None:
                cadre.remove(enfant)
            fichiers = lister(dossier)
            if not fichiers:
                vide = Gtk.Label(label=_k("page_vide"), xalign=0); vide.add_css_class("dim-label"); cadre.append(vide)
            for nom, taille in fichiers:
                ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                texte = Gtk.Label(label=f"{nom}  ({taille / 1048576:.1f} Mo)", xalign=0, hexpand=True, wrap=True)
                ligne.append(texte)
                origine = _origine_zip(Path(dossier) / nom) if zone == "projets" and nom.endswith(".zip") else ""
                if not origine or Path(origine).parent != racine:      # un projet du dossier des projets reste toujours visible
                    retirer = Gtk.Button(label=_k("retirer"))
                    retirer.connect("clicked", lambda _b, p=Path(dossier) / nom: self._depot_retirer(p))
                    ligne.append(retirer)
                cadre.append(ligne)
        return False

    def _depot_retirer(self, chemin):
        """Retire la copie mise à disposition (l'original et le projet ne sont pas touchés)."""
        try:
            chemin.unlink(missing_ok=True)
        except OSError as exc:
            self.show_toast(tf("serveur_fichiers:erreur", exc))
        self._depot_lister()

    def _depot_choisir_fichiers(self, parent):
        selecteur = Gtk.FileDialog(title=_k("ajouter_bac"))
        try:
            personnel = dossier_personnel(get_graphical_session_user()[1])
            selecteur.set_initial_folder(Gio.File.new_for_path(str(personnel)))
        except Exception:
            signaler_erreur()
        selecteur.open_multiple(parent, None, self._depot_fichiers_choisis)

    def _depot_fichiers_choisis(self, selecteur, resultat):
        try:
            fichiers = selecteur.open_multiple_finish(resultat)
        except GLib.Error:
            return      # annulé
        chemins = [fichiers.get_item(i).get_path() for i in range(fichiers.get_n_items())]
        bac = _dossiers_partage()["bac"]

        def _travail():
            for chemin in filter(None, chemins):
                try:
                    cible = ajouter_au_bac(chemin, bac)
                    GLib.idle_add(self._depot_disponible, cible)
                except Exception as exc:
                    GLib.idle_add(self._depot_signaler, exc)
        threading.Thread(target=_travail, daemon=True).start()

    def _depot_exporter(self, projet):
        if self._depot_export:
            return
        self._depot_export = True
        if self._depot_ui:
            self._depot_ui["exporter"].set_sensitive(False)
        self.show_toast(tf("serveur_fichiers:export_en_cours", projet.name))
        dossier = _dossiers_partage()["projets"]

        def _travail():
            try:
                cible = exporter_projet(projet, preparer_partage(dossier))
                GLib.idle_add(self._depot_disponible, cible)
            except Exception as exc:
                GLib.idle_add(self._depot_signaler, exc)
            finally:
                GLib.idle_add(self._depot_export_fini)
        threading.Thread(target=_travail, daemon=True).start()

    def _depot_export_fini(self):
        self._depot_export = False
        if self._depot_ui:
            self._depot_ui["exporter"].set_sensitive(True)
        return False

    def _depot_journal(self, ligne: str):
        """Suivi des téléchargements : terminal de Serena et <dossier de travail>/logs/telechargements.log."""
        with journal_fichier.ouvrir(work_subdir("logs") / "telechargements.log", "ab") as journal:
            journal.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {ligne}\n".encode("utf-8", errors="replace"))
        GLib.idle_add(self.terminal._log, ligne)

    def _depot_disponible(self, chemin):
        message = tf("serveur_fichiers:disponible", Path(chemin).name)
        self.show_toast(message); self.terminal._log(message)
        self._depot_lister()
        return False

    def _depot_signaler(self, exc):
        message = tf("serveur_fichiers:erreur", exc)
        self.show_toast(message); self.terminal._log(message)
        return False

    def _depot_choisir(self, cle, valeur):
        cfg = dict(self.get_config())
        cfg["serveur_fichiers_" + cle] = valeur
        save_config(cfg)
        self._depot_afficher()

    def _depot_afficher(self):
        """Met la fenêtre de gestion à l'état réel (arrêté, démarrage, actif)."""
        ui, depot = self._depot_ui, self._depot
        if not ui:
            return
        libre = not depot and not self._depot_demarrage
        for cle in _CHOIX:
            ui[cle].set_sensitive(libre)
        ui["demarrer"].set_sensitive(libre)
        ui["eteindre"].set_sensitive(depot is not None)
        ui["avis"].set_visible(self._depot_reglage("acces") == "public")
        ui["voir"].set_visible(depot is not None)
        if not depot:
            ui["voir"].set_active(False)
        voir = ui["voir"].get_active()
        ui["voir"].set_label(_k("masquer_code" if voir else "voir_code"))
        # (titre, contenu) de chaque QR ; contenu vide : ni fabriqué ni affiché
        qr = {"adresse": (_k("qr_adresse"), depot.url if depot else ""),
              "onion": (_k("qr_onion"), self._depot_onion if depot else ""),
              "code": (_k("qr_code_connexion"), f"{depot.url}#{quote(depot.code, safe='')}" if depot else ""),      # visible sans clic (pas de clavier ni souris)
              "admin": (_k("qr_admin"), depot.code_admin if depot and voir else "")}
        manque = False
        for nom, (titre, donnees) in qr.items():
            image = self._depot_image_qr(donnees) if donnees else None
            manque = manque or bool(donnees and not image)
            ui["qr_" + nom].set_filename(image)
            ui["qr_" + nom].set_visible(bool(image))
            ui["titre_qr_" + nom].set_label(titre)
            ui["titre_qr_" + nom].set_visible(bool(image))
            ui["case_qr_" + nom].set_visible(bool(image))      # sinon la case vide garde sa place
        if not depot:
            ui["info"].set_label(_k("demarrage" if self._depot_demarrage else "arrete"))
            return
        texte = tf("serveur_fichiers:actif", depot.url, depot.code if voir else _MASQUE, depot.dossier)
        if voir:
            texte += "\n" + tf("serveur_fichiers:code_admin", depot.code_admin)
        if self._depot_onion:
            texte += "\n" + tf("serveur_fichiers:tor_adresse", self._depot_onion)
        if depot.https:
            texte += "\n" + _k("avis_certificat")
        if manque:
            texte += "\n" + _k("qr_absent")
        ui["info"].set_label(texte)

    def _depot_dossier(self):
        choix = self._depot_reglage("dossier")
        if choix == "projet":
            return self._require_project()
        personnel = dossier_personnel(get_graphical_session_user()[1])   # ~ de l'utilisateur, pas /root
        return personnel if choix == "personnel" else telechargements(personnel)

    def _depot_changer_code(self, champ):
        """Code de connexion choisi par l'utilisateur, pris en compte sans redémarrer."""
        code = champ.get_text().strip()
        if not code_valide(code):
            self.show_toast(_k("code_invalide"))
            return
        ecrire_etat(_fichier_etat(), code=code)
        if self._depot:
            self._depot.code = code
            self._depot.essais.clear()
            self._depot.essais_relais.clear()
            self._depot.sessions.clear()  # les appareils connectés doivent saisir le nouveau code
        champ.set_text("")
        self.show_toast(_k("code_ok"))
        self._depot_afficher()

    def _depot_changer_code_admin(self, champ):
        """Code administrateur choisi par l'utilisateur : 8 chiffres, pris en compte sans redémarrer."""
        code = champ.get_text().strip()
        if not (8 <= len(code) <= 64 and code.isprintable()):
            self.show_toast(_k("code_admin_invalide"))
            return
        ecrire_etat(_fichier_etat(), code_admin=code)
        if self._depot:
            self._depot.code_admin, self._depot.essais_admin = code, 0
        champ.set_text("")
        self.show_toast(_k("code_admin_ok"))
        self._depot_afficher()

    def _depot_reinitialiser_code(self, *_):
        """Nouveau jeton : les appareils qui avaient l'ancien doivent saisir celui-ci."""
        code, admin = nouveau_code(), nouveau_code()
        ecrire_etat(_fichier_etat(), code=code, code_admin=admin)
        if self._depot:
            self._depot.code = code
            self._depot.code_admin, self._depot.essais_admin = admin, 0
            self._depot.essais.clear()
            self._depot.essais_relais.clear()
            self._depot.sessions.clear()  # toutes les places sont libérées
        self.show_toast(_k("code_reinitialise"))
        self._depot_afficher()

    def _depot_eteint(self) -> bool:
        """Vrai seulement après un arrêt explicite (au premier lancement, rien n'est écrit : le serveur démarre)."""
        return lire_etat(_fichier_etat()).get("actif") is False

    def _depot_reprendre(self, essais=20):
        """Au démarrage de Serena : allume le serveur, sans aucune fenêtre de mot de passe."""
        if self._depot or self._depot_demarrage or self._depot_eteint():
            return False
        if self._depot_reglage("dossier") == "projet" and not self.get_project_root() and essais:
            GLib.timeout_add_seconds(3, self._depot_reprendre, essais - 1)   # le projet n'est pas encore rouvert
            return False
        self._depot_montrer = True
        self._run_file_server_start(reprise=True)
        return False

    def _depot_suivre_adresse(self, depot, essais):
        if self._depot is not depot:
            return False
        self._depot_afficher()
        if essais > 1:
            GLib.timeout_add_seconds(5, self._depot_suivre_adresse, depot, essais - 1)
        return False

    def _depot_profil(self, action, corps):
        """« Mon profil » demandé par la page (fil du serveur) ; l'avatar de Serena suit."""
        p = authors.modifier(action, corps)
        if action != "lire":
            GLib.idle_add(lambda: self.app_principale._maj_avatar() and False)
        return p

    def _depot_langue(self):
        """(choix enregistré, langues installées) ; « auto » = suivre le système."""
        codes = i18n.available_languages()
        choix = self.app_principale.config.get("language", i18n.AUTO_LANGUAGE)
        return (choix if choix in codes else i18n.AUTO_LANGUAGE), codes

    def _depot_changer_langue(self, code):
        """Langue choisie depuis la page : enregistrée, puis chargée. La fenêtre n'est pas reconstruite (terminaux et serveurs continuent)."""
        cfg = self.app_principale.config
        cfg["language"] = code
        save_config(cfg)
        i18n.load_language(code)

    def _depot_serena_etat(self):
        """Veilleuse de la page : texte de la mise à jour en attente (serena_veille), "" si à jour."""
        veille = getattr(self.app_principale, "_veille_serena", None)
        r = veille.etat() if veille else None
        return tf("serena_veille.py:disponible", r["nouveaux"], r["modifies"], r["supprimes"]) if r else ""

    def _depot_serena(self, action, source="", valeur="", branche=""):
        """Vérifier / mettre à jour Serena depuis la page (fil du serveur). Aucun fichier absent de la source n'est supprimé."""
        cfg = self.app_principale.config
        if action == "basculer":   # dépôt déjà réglé : seule la source change, branche et cible sont gardées
            cfg["serena_update_source"] = "git"
            save_config(cfg)
            return {"texte": _k("page_serena_bascule")}
        if source:      # choisie sur la page : « git », « zip » ou « dossier »
            genre, cible = source, (cfg.get("serena_update_cible") or "").strip() or serena_update.INSTALL_DIR
        else:
            depot, ref, cible = _source_serena(cfg)
            copie = synchroniser_git(depot, ref, work_subdir("cache", "serveur_fichiers") / "serena", git_support.clone_env(shutil.which("git") or "git"))
            genre, valeur, branche = "dossier", str(copie), ""
        plan = serena_update.analyser(genre, valeur, branche, cible, list(cfg.get("serena_update_conserves") or []), maj_choix.omis_de(cfg, cible))
        try:
            # la veilleuse ne suit que la source réglée
            if not source and (veille := getattr(self.app_principale, "_veille_serena", None)):
                veille.noter(None if plan.vide else {"nouveaux": len(plan.nouveaux), "modifies": len(plan.modifies), "supprimes": len(plan.supprimes)})
            if plan.vide:
                return {"texte": _k("serena_a_jour")}
            resume = tf("serena_veille.py:disponible", len(plan.nouveaux), len(plan.modifies), len(plan.supprimes))
            if action == "verifier":
                return {"texte": resume}
            serena_update.appliquer(plan)
            courante = serena_update.est_installation_courante(plan.cible)
        finally:
            plan.nettoyer()
        GLib.idle_add(self.terminal._log, resume)
        if courante:   # le temps d'envoyer la réponse à la page
            GLib.timeout_add(1500, redemarrer_serena, self.app_principale)
        return {"texte": _k("serena_appliquee"), "redemarre": courante}

    def _run_file_server_start(self, *_, reprise=False):
        if self._depot or self._depot_demarrage:
            self.show_toast(_k("deja")); return
        try:
            dossier = self._depot_dossier()
            if dossier is None:
                return
            etat = lire_etat(_fichier_etat())
            certificats = None
            if self._depot_reglage("protocole") == "https":
                certificats = chemins_certificat(self.get_config())
                if not certificats:
                    self.show_toast(_k("ssl_manquant")); self.terminal._log(_k("ssl_manquant"))
                    if self._depot_ui:
                        self._depot_ui["info"].set_label(_k("ssl_manquant"))
                    return
            depot = ServeurDepot(
                dossier, PORT, {k: _k("page_" + k) for k in TEXTES},
                sur_recu=lambda p: GLib.idle_add(self._depot_recu, str(p)),
                sur_erreur=lambda e: GLib.idle_add(self.terminal._log, tf("serveur_fichiers:erreur", e)),
                public=self._depot_reglage("acces") == "public",
                git=self._depot_git,
                session_unique=True,
                memoire=_fichier_etat().with_name("serveur_fichiers_memoire.json"),
                tous_projets=True,
                facteur=double_facteur.DoubleFacteur(_config_2fa),
                canal=Canal(work_subdir("canal"), python=lambda racine: venv_projet.python_projet(racine, self.get_config()),
                            env=lambda: dict(zip(("SERENA_API_URL", "SERENA_API_TOKEN"), acces_interne(self.app_principale))),
                            sur_erreur=lambda e: GLib.idle_add(self.terminal._log, tf("serveur_fichiers:erreur", e))),
                cloner=self._depot_cloner,
                hotes=lambda: [h for h, _u in git_support.list_logins()],
                code=str(etat.get("code") or ""),
                serena=self._depot_serena,
                ia=PageIA(self.app_principale),
                blackops=PageBlackOps(self.app_principale),
                agentgy=PageAgentGy(self.app_principale),
                llama=PageLlama(self.app_principale),
                serveurs=PageServeursDjango(self.app_principale),
                hub=PageHub(self.app_principale, work_subdir("conf") / "hub_sources.json", apres_maj=lambda d: GLib.idle_add(self._depot_hub_maj, d)),
                serena_etat=self._depot_serena_etat,
                code_admin=str(etat.get("code_admin") or nouveau_code()),
                comptes=self._depot_comptes,
                gestion=self._depot_gestion,
                superadmin=self._depot_superadmin,
                ops=self._depot_ops,
                services=lambda action, nom: {"services": mini_services.etats(self.get_config())} if action == "etat" else mini_services.agir(nom, action, self, _sur_principal),
                serena_git=lambda: _source_serena(self.app_principale.config) is not None,
                serena_depot=lambda: bool((self.app_principale.config.get("serena_update_repo") or "").strip()),
                projet=lambda: Path(r) if (r := self.get_project_root()) else None,
                appliquer=self._depot_appliquer,
                examiner=lambda racine, data: examiner_update(self.app_principale, racine, data),
                sur_modifie=self._depot_modifie,
                sur_journal=self._depot_journal,
                sur_deplace=self._depot_deplace,
                projets=work_subdir("projects"),
                createur=self._depot_creer,
                types=creation_projets.types_disponibles(),
                utilisateur=_utilisateur,
                profil=self._depot_profil,
                langue=(self._depot_langue, self._depot_changer_langue, lambda: {k: _k("page_" + k) for k in TEXTES}),
                sur_installe=lambda p: GLib.idle_add(self._depot_installe, str(p)),
                partages={z: preparer_partage(d) for z, d in _dossiers_partage().items()})
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            self.show_toast(tf("serveur_fichiers:erreur", exc))
            self.terminal._log(tf("serveur_fichiers:erreur", exc)); return
        depot.sur_connexion = lambda: GLib.idle_add(self.app_principale._projet_gtk_liberer)
        self._depot_demarrage = True
        self._depot_afficher()

        def _travail():
            if certificats:
                if certificats[0] == certificat_ssl.CERT:       # adresse IP changée ou ancien certificat : refait
                    try:
                        certificat_ssl.assurer(lancer=lambda a: self._depot_root(["sudo", *a], reprise))
                    except Exception:
                        signaler_erreur()                       # le certificat en place reste servi
                try:
                    depot.chiffrer(contexte_tls(*certificats, lambda c: self._depot_lire_protege(c, reprise)))
                except Exception as exc:
                    GLib.idle_add(self._depot_echec, depot, exc)
                    return
            try:
                ouvert = self._depot_ouvrir_port(depot.port, reprise)
                for port in _ports_relais(depot.port):      # relais Agent GY et Django (jamais en accès public)
                    if not depot.public and (plus := self._depot_ouvrir_port(port, reprise)):
                        ouvert = (plus[0], sorted({*plus[1], *(ouvert[1] if ouvert else [])}))
            except Exception:
                signaler_erreur()
                ouvert = None
            GLib.idle_add(self._depot_pret, depot, ouvert)
        threading.Thread(target=_travail, daemon=True).start()

    def _depot_root(self, argv, silencieux):
        """Commande root ; `silencieux` (reprise au démarrage) : `sudo -n` seul, jamais de fenêtre de mot de passe."""
        if silencieux:
            return subprocess.run(["sudo", "-n", *argv[1:]], capture_output=True, text=True, timeout=60)
        return self._sudo_run(argv, capture_output=True, text=True)

    def _depot_lire_protege(self, chemin, silencieux=False) -> bytes:
        r = self._depot_root(["sudo", "cat", str(chemin)], silencieux)
        if r.returncode != 0:
            raise PermissionError(r.stderr.strip()[-200:] or str(chemin))
        return r.stdout.encode()

    def _depot_echec(self, depot, exc):
        depot.fermer()
        self._depot_demarrage = self._depot_tor_voulu = False
        message = tf("serveur_fichiers:erreur", exc)
        self.show_toast(message); self.terminal._log(message)
        self._depot_afficher()
        if self._depot_ui:
            self._depot_ui["info"].set_label(message)
        return False

    def _depot_log(self, message):
        GLib.idle_add(self.terminal._log, message)

    def _depot_ouvrir_port(self, port: int, silencieux=False):
        """Ouverture gardée jusqu'à « Éteindre » ; avec ou sans pare-feu, le serveur démarre."""
        if shutil.which("firewall-cmd"):
            r = self._depot_root(["sudo", "sh", "-c", _OUVRIR_FIREWALLD.format(port=port)], silencieux)
            if r.returncode == 3:
                self._depot_log(_k("parefeu_inactif")); return None
            if r.returncode != 0:
                self._depot_log(tf("serveur_fichiers:parefeu_refus", port)); return None
            zones = r.stdout.split()
            return ("firewalld", zones) if zones else None
        if shutil.which("ufw"):
            r = self._depot_root(["sudo", "ufw", "allow", f"{str(port).replace('-', ':')}/tcp"], silencieux)
            if r.returncode != 0:
                self._depot_log(tf("serveur_fichiers:parefeu_refus", port)); return None
            return None if "Skipping" in r.stdout else ("ufw", [])
        self._depot_log(_k("parefeu_absent"))
        return None

    def _depot_annoncer(self, depot):
        """Double facteur activé : l'adresse part par SMS ou e-mail au lancement et à chaque changement (annonce.py)."""
        time.sleep(2)      # _depot_pret finit d'installer le serveur
        annonce.suivre(_config_2fa, lambda: (depot.url, self._depot_onion), lambda: self._depot is depot,
                       envoye=lambda: self._depot_log(_k("adresse_envoyee")),
                       erreur=lambda e: self._depot_log(tf("serveur_fichiers:erreur", e)),
                       attendre_tor=lambda: self._depot_tor_voulu)

    def _depot_pret(self, depot, ouvert):
        self._depot_demarrage = False
        depot.demarrer()
        threading.Thread(target=self._depot_annoncer, args=(depot,), daemon=True).start()
        etat = lire_etat(_fichier_etat())
        ouvert = ouvert or (etat.get("parefeu") if etat.get("port") == depot.port else None)   # port déjà ouvert par nous avant le redémarrage
        ecrire_etat(_fichier_etat(), actif=True, code=depot.code, code_admin=depot.code_admin, port=depot.port, parefeu=ouvert)
        self._depot, self._depot_parefeu = depot, ouvert
        try:
            _demarrage_session(True)
        except OSError as exc:
            self.terminal._log(tf("serveur_fichiers:erreur", exc))
        self.terminal._log(tf("serveur_fichiers:actif", depot.url, _MASQUE, depot.dossier))
        self._set_dot("serveur_fichiers", True)
        self._depot_afficher()
        self._depot_tor_voulu, self._depot_tor_essais = False, 0
        self._depot_exposer_tor(depot)      # serveur actif = adresse .onion active, sans rien à cliquer
        if self._depot_montrer:      # fin du démarrage : le QR repasse devant
            self._depot_montrer = False
            self._depot_dialog.present()
            GLib.timeout_add_seconds(5, self._depot_suivre_adresse, depot, 36)      # Wi-Fi connecté après coup : QR refait
        return False

    # ── Accès par adresse .onion (même processus Tor que les autres serveurs) ──
    def _run_file_server_tor_start(self, *_):
        if self._depot:
            self._depot_exposer_tor(self._depot)
            return
        self._depot_tor_voulu = True
        if not self._depot_demarrage:
            self._run_file_server_start()
            if not self._depot_demarrage:      # démarrage refusé (dossier, certificat, port)
                self._depot_tor_voulu = False

    def _depot_exposer_tor(self, depot):
        ecrire_etat(_fichier_etat(), tor=True)
        port_onion, schema = (443, "https") if depot.https else (80, "http")

        def _travail():
            try:
                _preparer_tor_au_besoin()
                slug = tor._slugify(_SERVICE_ONION)
                try:
                    torrc = tor.TORRC_PATH.read_text(encoding="utf-8")
                except OSError:
                    torrc = ""
                bloc = torrc.partition(tor._BEGIN_RE.format(name=slug))[2].partition(tor._END_RE.format(name=slug))[0]
                # Déjà exposé sur ce port (reprise au démarrage) : ni redémarrage de Tor ni mot de passe.
                adresse = tor.saved_onion_address(slug) if f"HiddenServicePort {port_onion} 127.0.0.1:{depot.port}\n" in bloc else ""
                if not adresse:
                    ok, _slug, hs_dir = tor.expose_service_on_tor(_SERVICE_ONION, depot.port, port_onion, self._depot_log, extra_lines=[
                        "HiddenServiceEnableIntroDoSDefense 1", "HiddenServiceEnableIntroDoSRatePerSec 25", "HiddenServiceEnableIntroDoSBurstPerSec 200"])
                    adresse = tor.read_onion_address_sync(hs_dir, self._depot_log) if ok else ""
                if self._depot is not depot or not lire_etat(_fichier_etat()).get("tor"):      # éteint pendant l'exposition : rien ne doit rester exposé
                    tor.remove_hidden_service(_SERVICE_ONION, self._depot_log)
                    return
                GLib.idle_add(self._depot_tor_pret, f"{schema}://{adresse}" if adresse else "")
            except Exception:
                signaler_erreur()
                GLib.idle_add(self._depot_tor_pret, "")
        threading.Thread(target=_travail, daemon=True).start()

    # ── Portes Tor d'Agent GY et de Black Ops : ouvertes quand leur serveur tourne et que le Tor de Serena est actif ──
    _portes_suivies = False

    def _portes_ouvrir(self, *_):
        """Aussi rappelé à chaque lancement ou arrêt (bureau, page, démarrage automatique)."""
        if not self._portes_suivies:
            self._portes_suivies = True
            for _nom, module, *_reste in _PORTES:
                module.connecter(self._portes_ouvrir)
        depot = self._depot
        if not depot or depot.public or not lire_etat(_fichier_etat()).get("tor"):
            return
        threading.Thread(target=self._portes_travail, args=(depot,), daemon=True).start()

    def _portes_travail(self, depot):
        with _VERROU_PORTES:
            for nom, module, service, titre, chemin in _PORTES:
                try:
                    if self._depot is not depot or not lire_etat(_fichier_etat()).get("tor"):
                        return
                    if titre in depot.onions or not module.en_marche():
                        continue
                    port = depot.porte_tor(nom)
                    slug = tor._slugify(service)
                    try:
                        torrc = tor.TORRC_PATH.read_text(encoding="utf-8")
                    except OSError:
                        torrc = ""
                    bloc = torrc.partition(tor._BEGIN_RE.format(name=slug))[2].partition(tor._END_RE.format(name=slug))[0]
                    adresse = tor.saved_onion_address(slug) if f"HiddenServicePort 80 127.0.0.1:{port}\n" in bloc else ""
                    if not adresse:
                        ok, _slug, hs_dir = tor.expose_service_on_tor(service, port, 80, self._depot_log, extra_lines=[
                            "HiddenServiceEnableIntroDoSDefense 1", "HiddenServiceEnableIntroDoSRatePerSec 25", "HiddenServiceEnableIntroDoSBurstPerSec 200"])
                        adresse = tor.read_onion_address_sync(hs_dir, self._depot_log) if ok else ""
                    if self._depot is not depot or not lire_etat(_fichier_etat()).get("tor"):
                        tor.remove_hidden_service(service, self._depot_log)
                        return
                    if adresse:
                        depot.onions[titre] = f"http://{adresse}{chemin}"
                        self._depot_log(f"{titre} : {depot.onions[titre]}")
                except Exception:
                    signaler_erreur()

    def _portes_fermer(self):
        if self._depot:
            self._depot.onions.clear()

        def _travail():
            with _VERROU_PORTES:
                for _nom, _module, service, *_reste in _PORTES:
                    tor.remove_hidden_service(service, self._depot_log)
        threading.Thread(target=_travail, daemon=True).start()

    def _depot_tor_pret(self, url):
        self._depot_onion = url
        if self._depot:
            self._depot.onion = url
        self._set_dot("serveur_fichiers_tor", bool(url))
        message = tf("serveur_fichiers:tor_adresse", url) if url else _k("tor_echec")
        self.terminal._log(message); self.show_toast(message)
        self._depot_afficher()
        if url:
            self._portes_ouvrir()
        # Échec (réseau pas encore là après un redémarrage, Tor pas prêt) : nouvelles tentatives, toutes les minutes.
        if not url and self._depot and self._depot_tor_essais < 30:
            self._depot_tor_essais += 1
            GLib.timeout_add_seconds(60, self._depot_reessayer_tor, self._depot)
        return False

    def _depot_reessayer_tor(self, depot):
        if self._depot is depot and not self._depot_onion and lire_etat(_fichier_etat()).get("tor"):
            self._depot_exposer_tor(depot)
        return False

    def _run_file_server_tor_stop(self, *_):
        """Retire seulement l'exposition Tor ; le serveur reste allumé et l'adresse est conservée."""
        self._depot_tor_voulu = False
        if not lire_etat(_fichier_etat()).get("tor"):
            return
        ecrire_etat(_fichier_etat(), tor=False)
        self._portes_fermer()
        self._depot_onion = ""
        if self._depot:
            self._depot.onion = ""
        self._set_dot("serveur_fichiers_tor", False)
        self._depot_afficher()
        threading.Thread(target=tor.remove_hidden_service, args=(_SERVICE_ONION, self._depot_log), daemon=True).start()

    def _depot_sur_gtk(self, fonction, attente=5):
        """Exécute `fonction` sur le fil GTK depuis le fil du serveur ; rend son résultat ou relève son erreur."""
        fini, resultat, erreur = threading.Event(), [None], []

        def faire():
            try:
                resultat[0] = fonction()
            except Exception as exc:
                erreur.append(exc)
            finally:
                fini.set()
            return False
        GLib.idle_add(faire)
        if not fini.wait(attente):
            raise TimeoutError
        if erreur:
            raise erreur[0]
        return resultat[0]

    def _depot_extension_etat(self) -> str:
        """Projet ouvert = extension : « installer » ou « maj » ; sinon (ou déjà à sa place d'installation) « »."""
        from ..extension_creator import est_extension
        r = self.get_project_root()
        if not r or not est_extension(r):
            return ""
        cible = Path(self.app_principale.extensions.root()) / Path(r).name
        if cible.resolve() == Path(r).resolve():
            return ""
        return "maj" if cible.exists() else "installer"

    def _depot_extension_installer(self) -> str:
        """Installe puis active l'extension ouverte ; rend la clé du message."""
        from ..extension_creator import installer
        if not self._depot_extension_etat():
            raise ValueError("protege")
        app = self.app_principale
        try:
            installee = installer(app.extensions.root(), self.get_project_root())
        except FileExistsError:
            raise ValueError("ext_conflit")
        if (app.config or {}).get("extensions_enabled", True) is False:
            return "pj_ext_inactive"
        app.extensions.set_enabled(installee.name, True)
        return "pj_ext_ok"

    def _depot_gtk(self) -> dict | None:
        """Projet ouvert plugin ou GTK : réglage et points d'entrée proposés (None sinon)."""
        from ... import projet_gtk as pg
        from ..plugin_install import entry_of
        r = self.get_project_root()
        if not r or (Path(r) / "extension.py").is_file() or pg.contient_gscode(r):
            return None
        r = Path(r)
        vu = getattr(self, "_depot_detection", None)
        if not vu or vu[0] != r or time.monotonic() - vu[1] > 30:      # l'onglet relit toutes les 4 s
            vu = self._depot_detection = (r, time.monotonic(), pg.detecter(r))
        conf, plugin = pg.lire(r), entry_of(r)
        propres = [x for x in (conf["entree"], plugin.relative_to(r).as_posix() if plugin else "") if pg.entree_valide(r, x)]
        entrees = list(dict.fromkeys(propres + vu[2]))
        return {**conf, "chemin": str(r), "entree": entrees[0], "entrees": entrees} if entrees else None

    def _depot_ajout(self, gtk) -> str:
        """Proposition d'installation : « ei »/« em » (extension), « pi »/« pm » (plugin), « » sinon."""
        if etat := self._depot_sur_gtk(self._depot_extension_etat):
            return "e" + etat[0]
        if not gtk:
            return ""
        dossier, r = get_plugins_dir(self.get_config()), Path(gtk["chemin"])
        if r.resolve().parent == dossier.resolve():
            return ""
        return "pm" if (dossier / r.name).exists() else "pi"

    def _depot_gtk_action(self, action, d):
        """Réglage, lancement et installation en plugin du projet ouvert, avec le code de l'application."""
        from ... import projet_gtk as pg
        from ..plugin_install import installer_projet
        gtk = self._depot_gtk()
        if action == "installer_ajout" and self._depot_sur_gtk(self._depot_extension_etat):
            return {"cle": self._depot_sur_gtk(self._depot_extension_installer, 60)}
        if not gtk or d.get("chemin") != gtk["chemin"]:      # projet changé entre-temps
            raise ValueError("protege")
        if pg.ecrire(gtk["chemin"], d.get("entree"), d.get("auto"), d.get("plein_ecran")) or not d.get("entree"):
            raise ValueError("gtk_entree")
        app = self.app_principale
        self._depot_sur_gtk(app._projet_gtk_refresh_button)
        if action == "installer_ajout":
            try:
                installer_projet(get_plugins_dir(self.get_config()), gtk["chemin"], d["entree"])
            except FileExistsError:
                raise ValueError("plugin_conflit")
            self._depot_sur_gtk(self._refresh_plugins)
            return {"cle": "pj_plugin_ok"}
        lancer = {"lancer_gtk": app._projet_gtk_lancer, "lancer_gtk_separe": app._projet_gtk_lancer_separe}.get(action)
        if lancer and not self._depot_sur_gtk(lancer, 60):
            raise ValueError("gtk_lancement")
        return {}

    def _depot_interface_devant(self) -> bool:
        """L'interface GTK du projet est-elle la page affichée ?"""
        app = self.app_principale
        win = app._projet_gtk_vivante()
        return win is not None and win._gy_stack_slot is app._main_stack.get_visible_child()

    def _depot_retour_principal(self):
        """Ramène la page du serveur de fichiers (onglet QR codes) ; l'interface du projet reste ouverte derrière."""
        dialog = getattr(self, "_depot_dialog", None)
        slot = getattr(dialog, "_gy_stack_slot", None)
        if slot is not None and slot.get_parent() is self.app_principale._main_stack:
            dialog.present()
        else:                       # page fermée : reconstruite
            self._open_file_server_window()
        self._depot_onglets.set_current_page(0)

    def _depot_gestion(self, action, d):
        """Liste, ouvre ou supprime un projet depuis la page (fil du serveur)."""
        racine = work_subdir("projects").resolve()
        connus = {p.resolve() for p in racine.iterdir() if p.is_dir() and not p.name.startswith(".")} if racine.is_dir() else set()
        connus |= set(self._depot_projets())
        actif = Path(r).resolve() if (r := self.get_project_root()) else None
        if action == "retour":      # interface du projet → page du serveur de fichiers, onglet QR codes
            self._depot_sur_gtk(self._depot_retour_principal)
            return {}
        if action in ("installer_ajout", "reglage_gtk", "lancer_gtk", "lancer_gtk_separe"):
            return self._depot_gtk_action(action, d)
        if action == "etat":
            gtk = self._depot_gtk()
            return {"gtk": gtk, "ajout": self._depot_ajout(gtk), "interface": self._depot_sur_gtk(self._depot_interface_devant), "projets": [{"nom": p.name, "chemin": str(p), "actif": p == actif}
                                for p in sorted(connus, key=lambda p: (p != actif, p.name.lower()))]}
        saisi = Path(str(d.get("chemin", "")))
        cible = saisi.resolve()
        if action == "ouvrir_dossier":      # chemin libre (administrateur) : jamais « / » ni un dossier qui contient les projets
            if not saisi.is_absolute() or not cible.is_dir() or cible == racine or cible in racine.parents:
                raise ValueError("dossier")
        elif cible not in connus:      # seuls les projets listés
            raise ValueError("protege")

        def charge():      # le projet ouvert est la cible, ou la copie de travail qui en a été faite
            if not (r := self.get_project_root()):
                return False
            r = Path(r).resolve()
            marque = r / ".gscode_origin"
            return r == cible or marque.is_file() and marque.read_text(encoding="utf-8").strip() == str(cible)

        if action in ("ouvrir", "ouvrir_dossier"):
            fini = threading.Event()

            def ouvrir():
                try:
                    self.app_principale._open_project_path(cible, silent=True)      # sur place, sans fenêtre
                finally:
                    fini.set()
                return False
            GLib.idle_add(ouvrir)
            if not fini.wait(30) or not charge():
                raise ValueError("echecouvrir")
            return {}
        if cible == actif:
            raise ValueError("ouvert")
        if d.get("nom") != cible.name:
            raise ValueError("nom")
        if not suppression_permise(cible, git_support._home(), [racine.parent, racine]):
            raise ValueError("protege")
        shutil.rmtree(cible)
        for ligne in get_recent_projects_full(self.get_config()):
            if Path(ligne["path"]).resolve() == cible:
                delete_recent_project(self.get_config(), ligne["id"])
        partage = preparer_partage(_dossiers_partage()["projets"])
        for nom, _taille in lister(partage):      # son export n'est plus proposé au téléchargement
            if nom.endswith(".zip") and Path(_origine_zip(partage / nom) or "/").resolve() == cible:
                (partage / nom).unlink(missing_ok=True)
        return {}

    def _depot_superadmin(self, racine, d):
        """Super administrateurs d'un projet Django, depuis la page (fil du serveur)."""
        manage = next((m for m in (Path(racine) / "manage.py", *sorted(Path(racine).glob("*/manage.py"))) if m.is_file()), None)
        if manage is None:
            return {"erreur": "manage.py ?"}
        python = venv_projet.python_projet(Path(racine), self.get_config())
        if d["action"] == "migrer":
            return super_admin.migrer(python, manage, str(d.get("base") or "default"))
        return super_admin.appeler(python, manage, d)

    def _depot_comptes(self, action, d):
        """Identifiants changés depuis la page (fil du serveur). Les jetons ne sont jamais renvoyés."""
        git, homes = shutil.which("git") or "git", {str(git_support._home()), str(Path.home())}

        def config(home, *args):
            return subprocess.run([git, "config", "--global", *args], capture_output=True, text=True, timeout=10,
                                  env={**os.environ, "HOME": home})
        if action == "etat":
            home = str(git_support._home())
            return {"logins": git_support.list_logins(), "nom": config(home, "--get", "user.name").stdout.strip(),
                    "email": config(home, "--get", "user.email").stdout.strip()}
        if action == "git":
            git_support.save_token(d.get("hote"), d.get("utilisateur"), d.get("jeton"))
            git_support.ensure_global_helper(git)
        elif action == "retirer":
            git_support.remove_login(d.get("hote"))
        elif action == "identite":
            nom, email = d.get("nom", ""), d.get("email", "")
            if not nom.isprintable() or not nom or email.count("@") != 1 or any(c.isspace() for c in email):
                raise ValueError(action)
            for home in homes:
                for cle, valeur in (("user.name", nom), ("user.email", email)):
                    config(home, cle, valeur).check_returncode()
                if os.geteuid() == 0:      # le fichier reste à son propriétaire
                    proprietaire = os.stat(home)
                    os.chown(os.path.join(home, ".gitconfig"), proprietaire.st_uid, proprietaire.st_gid)
        elif action == "api":
            jeton = d.get("valeur", "")
            if len(jeton) < 16 or not code_valide(jeton):
                raise ValueError(action)

            def appliquer():
                app = self.app_principale
                app.config["plugin_api_token"] = jeton
                save_config(app.config)
                serveur = getattr(app, "plugin_api_server", None)
                if serveur:
                    serveur._token = jeton
                    if serveur._thread and serveur._thread.is_alive():
                        serveur.restart()
                return False
            GLib.idle_add(appliquer)
        else:
            ecrire_etat(_fichier_etat(), **{"code" if action == "code" else "code_admin": d["valeur"]})
        return {}

    def _depot_git(self, racine, action, message):
        """Commit (suivi du push s'il réussit) ou push seul, demandé par la page (fil du serveur) ; la même sortie va au terminal et à la page."""
        if action == "deploy":
            return self._depot_deploy(racine)
        if action == "restart":
            return self._depot_redemarrer(racine)
        if action in serveurs_projet.COMMANDES_DJANGO:
            return self._depot_django(racine, action)
        if action == "creer_depot":
            return self._depot_publier(racine, message)
        if action in ("branches", "basculer", "nouvelle_branche"):
            return self._depot_branche(racine, action, message)
        if action == "fetch_merge":
            code, sortie = git_support.fetch_merge(racine)
        elif action == "push":
            code, sortie = git_support.pousser_fusionner(racine)
        else:
            code, sortie = git_support.commande(racine, "commit_all", message or _k("page_maj_message"))
            # commit réussi, ou rien à valider (la mise à jour par zip a déjà fait le commit) : on pousse
            if not code or git_support.run(shutil.which("git") or "git", str(racine), ["status", "--porcelain"]) == (0, ""):
                code, envoi = git_support.pousser_auto(racine)
                sortie += "\n" + envoi
        aide = git_support.diagnostic(sortie) if code else None
        if aide == "network":       # rien de fautif : le commit reste fait, on le note seulement
            code, aide = HORS_LIGNE, None
            sortie += "\n" + _k("page_hors_ligne")
        if aide:
            sortie += "\n" + t("widgets/control_panel/git_commands.py:hint:" + aide)
        GLib.idle_add(self.terminal._log, sortie)
        return code, sortie

    def _depot_deploy(self, racine):
        """« Préparer le déploiement » demandé par la page : même action que dans l'explorateur de Serena."""
        profil = authors.charger()
        authors.ajouter_au_projet(racine, profil)
        res = deploy_hub.creer(racine, authors.nom_complet(profil))
        P = "widgets/file_panel/panel.py:deploy_hub_"
        lignes = [tf(P + "ok", ", ".join(res["crees"])) if res["crees"] else t(P + "deja")]
        if res["ignore"]:
            lignes.append(t(P + "gitignore"))
        signaler_ecriture(self.app_principale, racine, ["deploy/" + n for n in res["crees"]])
        sortie = "\n".join(lignes)
        GLib.idle_add(self.terminal._log, sortie)
        return 0, sortie

    def _depot_redemarrer(self, racine):
        """Redémarre les serveurs allumés de CE projet. Gunicorn : rechargement à chaud (HUP) ; les autres : arrêt puis même commande."""
        serveurs = serveurs_projet.detecter(racine)
        if not serveurs:
            return 1, _k("page_restart_rien")
        for s in serveurs:
            if s["genre"] == "gunicorn" and "--preload" not in s["argv"]:   # même port, même commande, sans coupure
                os.kill(s["pid"], signal.SIGHUP)
                continue
            nom, ancien = next(((k, p) for k, p in list(self.processes.items()) if p and p.pid == s["pid"]), (f"{s['genre']}_{s['pid']}", None))
            serveurs_projet.arreter(s["pid"])
            fin = time.time() + 3
            while ancien and self.processes.get(nom) is ancien and time.time() < fin:   # son fil le retire avant la relance
                time.sleep(0.1)
            GLib.idle_add(lambda s=s, n=nom: self._run_cmd(s["argv"], cwd=s["cwd"], name=n, extra_env=s["env"]) and False)
        time.sleep(4)
        relances = serveurs_projet.detecter(racine)
        ok = len(relances) >= len(serveurs)
        sortie = "\n".join([_k("page_restart_ok" if ok else "page_restart_echec"), *(" ".join(s["argv"]) for s in relances)])
        GLib.idle_add(self.terminal._log, sortie)
        return (0 if ok else 1), sortie

    def _depot_django(self, racine, commande):
        """makemigrations / migrate / collectstatic demandé par la page, avec le Python du projet ; la sortie va à la page."""
        manage = serveurs_projet.manage_py(racine)
        if not manage:
            return 1, "manage.py ?"
        r = subprocess.run([venv_projet.venv_projet.python_projet(racine, self.get_config()), str(manage), commande, "--noinput"], cwd=manage.parent,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                           timeout=600, env={**os.environ, "DJANGO_COLORS": "nocolor", "PYTHONDONTWRITEBYTECODE": "1"})
        sortie = "\n".join([f"▶ manage.py {commande}", *r.stdout.splitlines()[-200:]])
        GLib.idle_add(self.terminal._log, sortie)
        return r.returncode, sortie

    def _depot_cloner(self, projets, d):
        """Formulaire « Forker un dépôt » de la page (fil du serveur) : (clé, dossier, message)."""
        if d.get("copie"):      # « Cloner un projet » : le même clone que sur l'ordinateur, sans fork ni envoi
            cle, cible, detail = git_support.cloner_depuis_url(shutil.which("git") or "git", str(d.get("url", "")), projets, str(d.get("nom", "")))
            sortie = "\n".join(x for x in (tf("serveur_fichiers:page_clone_" + cle, cible), detail) if x)
            GLib.idle_add(self.terminal._log, sortie)
            return cle, cible, sortie
        lignes = []
        cle, cible, web = git_support.forker_depuis_url(
            shutil.which("git") or "git", str(d.get("url", "")), projets, str(d.get("hote", "")), str(d.get("nom", "")),
            bool(d.get("prive", True)), lignes.append)
        texte = t("widgets/create_remote_dialog.py:" + cle) if cle.startswith("err_") else tf("serveur_fichiers:page_fork_" + {"url": "url_refusee", "nom": "nom_refuse"}.get(cle, cle), web or cible)
        sortie = "\n".join([texte, *lignes])
        GLib.idle_add(self.terminal._log, sortie)
        return cle, cible, sortie

    def _depot_branche(self, racine, action, nom):
        """Liste, bascule ou création de branche demandée par la page (fil du serveur)."""
        git, cwd = shutil.which("git") or "git", str(racine)
        if action == "branches":
            locales, distantes = git_support.branches(git, cwd)
            noms = list(dict.fromkeys(locales + [b.split("/", 1)[-1] for b in distantes]))
            courante = git_support.run(git, cwd, ["branch", "--show-current"])[1].strip()
            return 0, json.dumps({"courante": courante, "branches": noms})
        tete = lambda: git_support.run(git, cwd, ["rev-parse", "-q", "--verify", "HEAD"])[1].strip()
        avant = tete()
        code, cle, sortie = git_support.basculer(git, cwd, nom, creer=action == "nouvelle_branche")
        if cle:
            sortie = _k("page_" + cle)
        apres = tete()
        if avant and apres != avant:      # l'arbre et l'éditeur de Serena suivent les fichiers de la nouvelle branche
            champs = git_support.run(git, cwd, ["diff", "--name-status", "--no-renames", "--relative", "-z", avant, apres])[1].split("\0")
            paires = list(zip(champs[::2], champs[1::2]))
            self._depot_deplace(racine, [f for e, f in paires if e != "D"], [f for e, f in paires if e == "D"])
        GLib.idle_add(self.terminal._log, sortie)
        return code, sortie

    def _depot_publier(self, racine, demande):
        """Dépôt distant demandé par la page : mêmes fonctions et mêmes messages que la fenêtre « Créer le dépôt distant »."""
        d = json.loads(demande)
        lignes = []
        cle, web, detail = git_support.publier(shutil.which("git") or "git", str(racine), str(d.get("hote", "")), str(d.get("nom", "")),
                                               bool(d.get("prive", True)), str(d.get("description", "")), lignes.append)
        P = "widgets/create_remote_dialog.py:"
        if cle == "lie":
            texte = _k("page_depot_lie")
        elif cle == "err_liaison":
            texte = tf(P + cle, web, detail)
        elif cle.startswith("ok_"):
            texte = tf(P + cle, web)
        else:
            texte = t(P + cle)
        sortie = "\n".join([texte, *lignes])
        GLib.idle_add(self.terminal._log, sortie)
        return (0 if cle.startswith("ok_") else 1), sortie

    def _depot_appliquer(self, racine, data):
        """Applique le zip reçu (fil du serveur) puis le signale aussi sur l'ordinateur."""
        r = apply_update(self.app_principale, racine, data, _k("page_maj_message"))
        message = f"{racine.name} — {_k('page_maj_ecrits')} : {len(r['applied_files'])}, {_k('page_maj_supprimes')} : {len(r['deleted_files'])}"
        if r["committed"]:
            message += f", {_k('page_maj_commit')}"
        if r["committed"]:      # push automatique ; un échec n'annule ni les fichiers écrits ni le commit
            code, envoi = git_support.pousser_auto(racine)
            aide = git_support.diagnostic(envoi) if code else None
            if aide:
                envoi += "\n" + (_k("page_hors_ligne") if aide == "network" else t("widgets/control_panel/git_commands.py:hint:" + aide))
            r["git_output"] = "\n".join(x for x in (r["git_output"], envoi) if x)
        if r["git_output"]:
            GLib.idle_add(self.terminal._log, r["git_output"])
        GLib.idle_add(lambda: (self.terminal._log(message), self.show_toast(message), False)[-1])
        return r

    def _depot_modifie(self, racine, fichier):
        """Fichier importé, remplacé ou édité depuis la page (fil du serveur)."""
        signaler_ecriture(self.app_principale, racine, [fichier])
        GLib.idle_add(self._depot_recu, str(racine / fichier))

    def _depot_deplace(self, racine, ecrits, supprimes):
        """Renommage ou suppression depuis la page (fil du serveur) : les anciens chemins sont signalés supprimés."""
        signaler_ecriture(self.app_principale, racine, ecrits, supprimes)
        GLib.idle_add(self.terminal._log, "\n".join([f"- {racine / f}" for f in supprimes] + [f"+ {racine / f}" for f in ecrits]))

    def _depot_recu(self, chemin):
        self.terminal._log(tf("serveur_fichiers:recu", chemin))
        self.show_toast(tf("serveur_fichiers:recu", Path(chemin).name))
        return False

    def _depot_creer(self, genre, projets, nom, uuid, description, dans=None):
        """Projet demandé par la page (fil du serveur) : mêmes créateurs que les dialogues de Serena, fiche d'auteur comprise."""
        cible = creation_projets.creer(genre, projets, nom, uuid, description, journal=self._assist_log, message=self._depot_log, dans=dans)
        authors.ajouter_au_projet(cible)
        return cible

    def _depot_hub_maj(self, dossier):
        """Le projet ouvert reflète les fichiers mis à jour par l'onglet Serena Hub."""
        racine = self.get_project_root()
        if racine and Path(racine).resolve() == Path(dossier).resolve():
            self.app_principale.file_panel.load_project(racine, self.app_principale.config)
        return False

    def _depot_installe(self, chemin):
        message = tf("serveur_fichiers:installe", chemin)
        self.show_toast(message); self.terminal._log(message)
        self._depot_lister()
        return False

    def _run_file_server_stop(self, *_):
        depot, ouvert = self._depot, self._depot_parefeu
        if not depot:
            return
        self._run_file_server_tor_stop()
        self._depot = self._depot_parefeu = None
        ecrire_etat(_fichier_etat(), actif=False, parefeu=None)   # arrêt demandé : pas de reprise ; le code est gardé
        try:
            _demarrage_session(False)
        except OSError as exc:
            self.terminal._log(tf("serveur_fichiers:erreur", exc))
        self._set_dot("serveur_fichiers", False)
        self._depot_afficher()

        def _travail():
            try:
                depot.arreter()
                ports = [depot.port, depot.port + 1, *_ports_relais(depot.port)]      # + 1 : ancien relais, refermé
                if ouvert and ouvert[0] == "firewalld":
                    cmd = "; ".join(f"firewall-cmd -q --zone='{z}' --remove-port={p}/tcp; firewall-cmd -q --permanent --zone='{z}' --remove-port={p}/tcp"
                                    for p in ports for z in ouvert[1] if z.replace("-", "").replace("_", "").isalnum())
                    self._sudo_run(["sudo", "sh", "-c", cmd])
                elif ouvert:
                    for p in ports:
                        self._sudo_run(["sudo", "ufw", "delete", "allow", f"{str(p).replace('-', ':')}/tcp"])
                self._depot_log(_k("arrete"))
            except Exception:
                signaler_erreur()
        self._depot_fil_arret = threading.Thread(target=_travail, daemon=True)
        self._depot_fil_arret.start()

    def _run_file_server_restart(self, *_):
        """Arrêt puis démarrage, une fois le port et le pare-feu libérés. Serveur éteint : simple démarrage."""
        if self._depot_demarrage:
            return
        fil = None
        if self._depot:
            self._run_file_server_stop()
            fil = self._depot_fil_arret

        def relancer():
            if fil and fil.is_alive():
                return True
            if not (self._depot or self._depot_demarrage):
                self._depot_montrer = True
                ecrire_etat(_fichier_etat(), actif=True)      # redémarrage demandé : ce n'est pas une extinction
                self._run_file_server_start()
            return False
        GLib.timeout_add(200, relancer)
