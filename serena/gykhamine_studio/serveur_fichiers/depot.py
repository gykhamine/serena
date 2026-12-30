"""Classe publique ServeurDepot."""
from __future__ import annotations

import hashlib
import hmac
import errno
import html
import json
import os
import secrets
import shutil
import time
import threading
from pathlib import Path
from urllib.parse import quote
try:
    from .. import serveurs_projet
except ImportError:
    import serveurs_projet
try:
    from ..doc_api import BUTS as BUTS_API
except ImportError:
    from doc_api import BUTS as BUTS_API
try:
    from ..doc_api import sections as sections_api
    from ..doc_agent import sections as sections_agent
except ImportError:
    from doc_api import sections as sections_api
    from doc_agent import sections as sections_agent
try:
    from ..types_projets import type_carte
except ImportError:
    from types_projets import type_carte
from .reglages import (ESSAIS_MAX, ESSAIS_TOTAL, FENETRE_RELAIS, LOGO, PORT, TEXTES, ZONES)
from .connexion import (_CONNEXION)
from .rendu import (_CSS_CHAMPS, _css_code, _css_types, _libelle_projet)
from .page_modele import (_PAGE)
from .carnet import carte as carte_carnet
from .page_blackops import CARTE as CARTE_BLACKOPS, CARTE_AGENTGY, CARTE_SERVEURS
from .page_llama import carte as carte_llama
from .page_deeper import pop_up as pop_up_deeper
from .requete import (_Requete)
from .serveur import (_Serveur)
from .session import (_cle_durable)
from .projets import (_origine_zip, exporter_projet, preparer_zip, _dossier_prets)
from .installee import CLE as CLE_SERENA, MODELES, RACINE as RACINE_SERENA
from .reseau import (adresse_locale)
from .fichiers import (code_valide, ecrire_etat, lire_etat, lister, nouveau_code)
from . import page_appli
from .page_services import carte as carte_services


def _data_auto(dossier) -> str:
    """Projet Serena seulement : attribut portant l'état de sa mise à jour automatique (" data-auto=1" : stable ; 0 : bêta)."""
    try:
        from .. import maj_auto
    except ImportError:      # importé hors du paquet (tests)
        import maj_auto
    d = maj_auto.paquet(dossier)
    return "" if d is None else f" data-auto={int(maj_auto.autorisee(d))}"


class ServeurDepot:
    sur_connexion = staticmethod(lambda: None)      # appelé à chaque code accepté (l'application le remplace)

    def __init__(self, dossier, port: int = PORT, textes: dict | None = None,
                 sur_recu=lambda p: None, sur_erreur=lambda e: None,
                 public: bool = False, partages: dict | None = None,
                 projet=lambda: None, appliquer=None, examiner=None, git=None,
                 serena_etat=lambda: "", code_admin: str = "",
                 code: str = "", serena=None, serena_git=lambda: False, serena_depot=lambda: False,
                 projets=None, hub=None, ia=None, blackops=None, agentgy=None, llama=None, serveurs=None, sur_installe=lambda p: None, sur_journal=lambda ligne: None, sur_modifie=lambda racine, fichier: None,
                 langue=None, createur=None, comptes=None, gestion=None, superadmin=None, services=None, ops=None, types: dict | None = None, utilisateur=lambda: None, profil=None,
                 sur_deplace=lambda racine, ecrits, supprimes: None, hotes=lambda: (), session_unique: bool = False, tous_projets: bool = False, cloner=None, memoire=None, facteur=None, canal=None):
        self.hub, self.ia = hub, ia
        self.comptes, self.gestion = comptes, gestion
        self.superadmin = superadmin
        self.services = services
        self.ops = ops
        self.canal = canal
        self.push = None
        if canal:
            try:
                try:
                    from ..push import Push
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
        self.fichier_memoire, self._memoire, self._verrou_memoire = memoire, {}, threading.Lock()
        self.hotes = hotes
        self.session_limitee, self.sessions, self.verrou_session = session_unique, set(), threading.Lock()
        self.rendues = set()      # places rendues volontairement
        self.fermees = set()      # fermées depuis un autre appareil : retour à la page de connexion
        self.appareils = {}       # jeton de session -> adresse, navigateur, début et dernière activité
        self.sur_deplace = sur_deplace
        self.photo = ""
        self.blackops = blackops
        self.agentgy = agentgy
        self.llama = llama
        self.serveurs = serveurs
        for nom, decalage in page_appli.DECALAGE.items():      # un relais par place : django0, django1…
            if nom.startswith("django"):
                setattr(self, nom, serveurs.porte(int(nom[6:])) if serveurs else None)
        self.createur, self.utilisateur = createur, utilisateur
        self.profil = profil
        self.langue = langue      # None (sans Serena) ou (lire() -> (choix, codes), changer(code), textes())
        self.types = dict(types) if createur and types else {"dossier": ()}
        self.sur_journal = sur_journal
        self.sur_modifie, self.ecriture = sur_modifie, threading.Lock()
        self.comparaisons = {}
        self.projets, self.sur_installe = projets, sur_installe
        self.tous_projets, self._exposition = tous_projets, None
        self._verrou_exposition = threading.Lock()
        self.projet, self.appliquer, self.git = projet, appliquer, git
        self.examiner, self.cloner = examiner, cloner
        self.serena_depot = serena_depot
        self.serena_racine = RACINE_SERENA
        self.serena_etat, self.code_admin, self.essais_admin = serena_etat, code_admin, 0
        self.serena, self.serena_git, self.serena_verrou = serena, serena_git, threading.Lock()
        self.maj_verrou = threading.Lock()
        self.dossier = Path(dossier).resolve()
        if not self.dossier.is_dir():
            raise NotADirectoryError(str(self.dossier))
        self.textes = {**TEXTES, **(textes or {})}
        self.sur_recu, self.sur_erreur = sur_recu, sur_erreur
        self.public, self.https = public, False
        self.onions: dict = {}      # « Agent GY », « Black Ops » -> adresse .onion
        self.relais: dict = {}      # relais vers Agent GY et Black Ops, ouverts à la demande
        self.partages = {z: Path(d) for z, d in (partages or {}).items() if z in ZONES}
        self.prets = _dossier_prets()      # ZIP construits au clic
        self._secret = secrets.token_bytes(32)     # signe les liens de téléchargement, jusqu'à l'arrêt du serveur
        self._cle_connexion = _cle_durable(memoire) if memoire else self._secret
        self.code = code if code_valide(code) else nouveau_code()
        self.essais: dict[str, int] = {}
        self.essais_relais: list[float] = []   # heures des codes faux arrivés par Tor ou un proxy local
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

    def relais_bloque(self) -> bool:
        limite = time.monotonic() - FENETRE_RELAIS
        self.essais_relais[:] = [h for h in list(self.essais_relais) if h > limite]
        return len(self.essais_relais) >= ESSAIS_MAX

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
                     **({"type": self._type(n), "export": os.path.isabs(_origine_zip(self.partages[z] / n)) if n.endswith(".zip") else False} if z == "projets" else {})}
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

    def racine_django(self, cle: str) -> Path:
        """Dossier du projet d'un des trois onglets (@blackops, @agentgy, @django-N) ou d'un projet exposé."""
        if not cle.startswith("@"):
            return self.cibles()[cle]
        if cle.startswith("@django-"):
            page = self.serveurs.porte(int(cle[8:]))
        else:
            page = {"@blackops": self.blackops, "@agentgy": self.agentgy}[cle]
        bo = page.bo()
        manage = bo.trouver_manage(bo.dossier(page.app.config))
        if manage is None:
            raise KeyError(cle)
        return Path(manage).parent

    def versions_serena(self) -> dict[str, Path]:
        """Projets exposés qui contiennent Serena (à la racine ou un à deux niveaux plus bas), sauf l'installation en cours :
        sources possibles de la mise à jour."""
        installe = Path(__file__).resolve().parents[1]
        def contient(d):
            return any((c.parents[1] / "config.py").is_file() and (c.parents[1] / "__init__.py").is_file()
                       and c.parents[1].resolve() != installe
                       for motif in ("app/core.py", "*/app/core.py", "*/*/app/core.py") for c in d.glob(motif))
        return {n: d for n, d in self.cibles().items() if contient(d)}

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
        """Onglet Tor : les adresses .onion (Serena, Agent GY, Black Ops) et un bouton pour copier chacune."""
        adresses = [(nom, url) for nom, url in (("Serena", self.onion), *sorted(self.onions.items())) if url]
        if not adresses:
            return ""
        x = {k: html.escape(self.textes["tor_" + k]) for k in ("titre", "copier")}
        blocs = "".join(
            f'<p><b>{html.escape(nom)}</b></p><p style="overflow-wrap:anywhere;user-select:all">{html.escape(url)}</p>'
            f'<button type="button" data-url="{html.escape(url)}" onclick="navigator.clipboard?navigator.clipboard.writeText(this.dataset.url):getSelection().selectAllChildren(this.previousElementSibling)">{x["copier"]}</button>'
            for nom, url in adresses)
        return f'<details class="carte" open data-onglet="{x["titre"]}"><summary>{x["titre"]}</summary>{blocs}</details>'

    def rafraichir_textes(self):
        if self.langue:
            self.textes = {**TEXTES, **self.langue[2]()}

    def page(self, public: bool | None = None) -> str:
        self.rafraichir_textes()   # la langue a pu changer (page ou ordinateur)
        public = self.public if public is None else public
        self.exposer_projets(attente=5)      # les listes de la page contiennent les projets ajoutés depuis
        page = _PAGE.replace("__CSS_CODE__", _css_code() + _css_types()).replace("__CSS_CHAMPS__", _CSS_CHAMPS)
        cibles = [] if public or not self.appliquer else list(self.cibles())
        x = {k: html.escape(self.textes["maj_" + k]) for k in ("case", "cible", "choisir_cible", "consigne")}
        dernier = self.lire_memoire("maj").get("projet") if cibles else None
        options = "".join(f'<option{" selected" if n == dernier else ""} value="{html.escape(n)}" data-t="{self._type(n, d)}"{"" if any((p / ".git").exists() for p in (d, *d.parents)) else " data-sansgit=1"}{" data-serveur=1" if serveurs_projet.detecter(d) else ""}{" data-django=1" if serveurs_projet.manage_py(d) else ""}{_data_auto(d)}>{html.escape(n)}</option>'
                          for n, d in (self.cibles().items() if cibles else ()))
        bloc = "" if not cibles else (
            f'<label><input id="m" type="checkbox" style="display:inline;width:auto"> {x["case"]}</label>'
            f'<div id="d" hidden><label for="q">{x["cible"]}</label>'
            f'<select id="q"><option value="">{x["choisir_cible"]}</option>{options}</select>'
            f'<label id="bl" hidden><input id="bt" type="checkbox" style="display:inline;width:auto"> {html.escape(self.textes["maj_beta"])}</label>{self._bloc_preparation()}'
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
        y2 = {k: html.escape(self.textes["envm_" + k]) for k in ("case", "cible")}
        page = page.replace("__MODELE__", "" if public or not self.ia else (
            f'<label><input id="k" type="checkbox" style="display:inline;width:auto"> {y2["case"]}</label>'
            f'<div id="kd" hidden><label for="kq">{y2["cible"]}</label><select id="kq"><option value="llama">Llama</option>'
            f'<option value="whisper">Whisper</option><option value="crispasr">CrispASR</option></select></div>'))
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
            x = {k: html.escape(self.textes["serena_" + k]) for k in (
                "verifier", "maj", "basculer", "source", "src_reglee", "src_projet", "projet", "src_git", "src_zip", "src_dossier", "url", "branche", "zip", "chemin")}
            bascule = "" if git or not self.serena_depot() else f'<button id="sg" type="button">{x["basculer"]}</button>'
            a = {k: html.escape(self.textes["serena_" + k]) for k in ("dispo", "admin")}
            veilleuse = f'<button id="sl" type="button" hidden><i></i><b>{a["dispo"]}</b></button><p id="sd" role="status" hidden></p>'
            admin = ""      # code administrateur : saisi dans le Profil seulement
            reglee = f'<option value="">{x["src_reglee"]}</option>' if git else ""
            brut = 'autocapitalize="none" autocorrect="off" spellcheck="false"'
            versions = "".join(f'<option value="{html.escape(n)}">{html.escape(n)}</option>' for n in self.versions_serena())
            projet = f'<option value="projet">{x["src_projet"]}</option>' if versions else ""
            choix = (f'<label for="ss">{x["source"]}</label><select id="ss">{reglee}{projet}<option value="git">{x["src_git"]}</option>'
                     f'<option value="zip">{x["src_zip"]}</option><option value="dossier">{x["src_dossier"]}</option></select>'
                     f'<div data-src="projet" hidden><label for="sp">{x["projet"]}</label><select id="sp">{versions}</select></div>'
                     f'<div data-src="git" hidden><label for="su">{x["url"]}</label><input id="su" type="url" inputmode="url" {brut}>'
                     f'<label for="smb">{x["branche"]}</label><input id="smb" {brut}></div>'
                     f'<div data-src="zip" hidden><label for="sz">{x["zip"]}</label><input id="sz" type="file" accept=".zip,application/zip"></div>'
                     f'<div data-src="dossier" hidden><label for="smd">{x["chemin"]}</label><input id="smd" {brut}></div>')
            onglet = (f'<details class="carte" open id="s" data-onglet="Serena"><summary>Serena</summary>{veilleuse}{admin}{bascule}{choix}'
                      f'<button id="sv" type="button">{x["verifier"]}</button><button id="sm" type="button">{x["maj"]}</button></details>')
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
                       # changement des codes : bloc à part, pour ne pas le confondre avec le code administrateur d'identification (en haut)
                       + f'<details id="cpc"><summary>{x["codes"]}</summary>'
                       + champ("code", "password") + valider("code")
                       + champ("code_admin", "password") + valider("admin") + '</details></details>')
            # code administrateur : saisi une fois, repris partout tant que l'onglet du navigateur reste ouvert ;
            # rétabli ici, avant les blocs qui s'en servent dès le chargement (Services)
            if self.code_admin:
                comptes_bloc += ('<script>(()=>{const a=document.getElementById("cp_admin");try{a.value=sessionStorage.getItem("admin")||""}catch(e){}'
                                 'a.addEventListener("input",()=>{try{sessionStorage.setItem("admin",a.value)}catch(e){}})})()</script>')
        if public or not self.profil:
            onglet += comptes_bloc
        if not public:
            from .page_formation import onglet as onglet_formation
            onglet += onglet_formation(self.textes)
        page = page.replace("__SERENA__", onglet)
        if self.hub and not public:
            try:
                from ..page_hub import onglet as onglet_hub
            except ImportError:
                from page_hub import onglet as onglet_hub
        page = page.replace("__LLAMA__", carte_llama(self.textes) if self.llama else "")      # aussi en accès public
        page = page.replace("__HUB__", (carte_services(self.textes) if self.services and not public else "") + (onglet_hub(self.textes) if self.hub and not public else "") + ("" if public else pop_up_deeper(self.textes)))
        bloc_ia = ""
        if self.ia and not public and (projets_ia := list(self.cibles())):
            try:
                from ..page_ia import onglet as onglet_ia
            except ImportError:
                from page_ia import onglet as onglet_ia
            try:
                from ..page_modeles import ONGLET as onglet_modeles
            except ImportError:
                from page_modeles import ONGLET as onglet_modeles
            # dans la carte « IA Serena » : hors d'une carte, le panneau s'affichait sous tous les onglets
            bloc_ia = onglet_ia(self.textes, projets_ia).replace("</details>\n<script>", onglet_modeles.replace("__titre__", html.escape(self.textes["ia_srv_titre"])) + "</details>\n<script>", 1)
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
            choix_langue = (f'<label for="lgs">{html.escape(self.textes["langue_titre"])}</label><select id="lgs">'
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
            f'<div id="invr" aria-live="polite"></div></details>' + carte_carnet(self.textes, self.cibles()) + (CARTE_BLACKOPS if self.blackops else "") + (CARTE_AGENTGY if self.agentgy else "") + (CARTE_SERVEURS.format(html.escape(self.textes["fp_sd_titre"])) if self.serveurs else ""))))
        d = {c: html.escape(self.textes["api_" + c]) for c in ("titre", "tout", "copier", "pour", "sommaire")}
        sections = list(enumerate(sections_api(self.textes), 1))
        sommaire = "".join(f'<button type="button" data-t="th{n}">{html.escape(titre)}</button>' for n, (titre, _) in sections)
        buts = "".join(f'<button type="button" class="dc" data-s="#intro,{",".join(f"#th{n},#doc{n}" for n in numeros)}">{html.escape(self.textes["api_but_" + but])}</button>'
                       for but, numeros in BUTS_API.items())
        agent = {c: html.escape(self.textes["agent_" + c]) for c in ("onglet", "onglet_serena", "copier_tout", "intro")}
        sections_ag = list(enumerate(sections_agent(self.textes), 1))
        sommaire_ag = "".join(f'<button type="button" data-t="agh{n}">{html.escape(titre)}</button>' for n, (titre, _) in sections_ag)
        blocs = "".join(f'<h3 id="agh{n}">{html.escape(titre)}</h3><button type="button" class="dc" data-s="#agi,#agh{n},#agd{n}">{d["copier"]} : {html.escape(titre)}</button>'
                        f'<pre id="agd{n}" style="white-space:pre-wrap;overflow-wrap:anywhere">{html.escape(texte)}</pre>'
                        for n, (titre, texte) in sections_ag)
        page = page.replace("__DOCAPI__", "" if public or not self.canal else (
            f'<details class="carte" open id="doc" data-onglet="{d["titre"]}"><summary>{d["titre"]}</summary>'
            f'<div class="actions" role="group"><button type="button" class="dso" data-p="docser" aria-pressed="true">{agent["onglet_serena"]}</button>'
            f'<button type="button" class="dso" data-p="docag" aria-pressed="false">{agent["onglet"]}</button></div><div id="docser">'
            # barre qui reste sous l\'en-tête : sommaire et copies, chacun dans son pop-up
            f'<div id="docb" style="position:sticky;top:4em;z-index:2;display:flex;justify-content:flex-end;gap:.4em;padding:.3em 0;background:Canvas">'
            f'<button type="button" class="gm-t" popovertarget="docs">☰ {d["sommaire"]}</button><div id="docs" class="gm-p" popover>{sommaire}</div>'
            f'<button type="button" class="gm-t" popovertarget="docc">⋯ {d["copier"]}</button><div id="docc" class="gm-p" popover><p>{d["pour"]}</p>{buts}'
            f'<button type="button" class="dc" data-s="">{d["tout"]}</button></div></div><pre id="intro" hidden>{html.escape(self.textes["api_intro"])}</pre>'
            + "".join(f'<h3 id="th{n}">{html.escape(titre)}</h3><button type="button" class="dc" data-s="#doc{n}">{d["copier"]} : {html.escape(titre)}</button>'
                      f'<pre id="doc{n}" style="white-space:pre-wrap;overflow-wrap:anywhere">{html.escape(texte)}</pre>'
                      for n, (titre, texte) in sections) +
            f'</div><div id="docag" hidden>'
            f'<div id="docbag" style="position:sticky;top:4em;z-index:2;display:flex;justify-content:flex-end;gap:.4em;padding:.3em 0;background:Canvas">'
            f'<button type="button" class="gm-t" popovertarget="docsag">☰ {d["sommaire"]}</button><div id="docsag" class="gm-p" popover>{sommaire_ag}</div>'
            f'<button type="button" class="gm-t" popovertarget="doccag">⋯ {d["copier"]}</button><div id="doccag" class="gm-p" popover>'
            f'<button type="button" class="dc" data-s="#agi,#docag h3,#docag pre:not(#agi)">{agent["copier_tout"]}</button></div></div>'
            f'<pre id="agi" style="white-space:pre-wrap;overflow-wrap:anywhere">{agent["intro"]}</pre>{blocs}</div></details>'))
        noms = [] if public else list(self.cibles())
        x = {k[3:]: html.escape(v) for k, v in self.textes.items() if k.startswith("fp_")}
        dossiers = self.cibles() if noms else {}
        options = "".join(f'<option value="{html.escape(n)}" data-t="{self._type(n, dossiers.get(n))}"{" data-git=1" if self.git and n in dossiers and any((p / ".git").exists() for p in (dossiers[n], *dossiers[n].parents)) else ""}>{_libelle_projet(n, self._type(n, dossiers.get(n)))}</option>' for n in noms)
        if self.serena and not public:      # la Serena qui tourne et ses modèles, directement dans l'arborescence
            options += "".join(f'<option value="{cle}">{html.escape(self.textes[nom])}</option>'
                               for cle, nom in ((CLE_SERENA, "serena_installee"), (MODELES, "modeles_dossier")))
        choix = x["choisir"]
        y = {k: html.escape(self.textes[k]) for k in ("arborescence", "fermer", "actions")}
        gestion = depuis_serveur = ""
        if self.gestion and not public:
            p = {k[3:]: html.escape(v) for k, v in self.textes.items() if k.startswith("pj_")}
            admin = ""      # code administrateur : saisi dans le Profil seulement
            gestion = (f'<div id="pj" hidden data-confirmer="{p["confirmer"]}"><p id="pje" hidden>{p["actif"]}</p><button id="pjo" type="button">{p["ouvrir"]}</button>'
                       f'<div id="pjg">{admin}<button id="pjs" type="button">{p["supprimer"]}</button></div></div>')
            if self.canal:      # l'arbre du disque passe par le canal
                depuis_serveur = f'<button id="pjd" type="button">{p["ouvrir_serveur"]}</button><div id="pja"></div>'
        page = page.replace("__FP__", "" if not noms and (public or not self.serena) else (
            f'<details class="carte" open id="fp" data-onglet="{x["titre"]}"><summary>{x["titre"]}</summary>'
            f'<button id="fo" type="button">{y["arborescence"]}</button>'
            + ("" if not self.canal else f'<button id="bo" type="button">{html.escape(self.textes["bac_titre"])}</button>') +
            ('' if not self.serena or public else ''.join(f'<button id="{i}" type="button">{html.escape(self.textes[k])}</button>' for i, k in (("so", "serena_ouvrir"), ("smo", "modeles_ouvrir")))) +
            f'<button id="fu" type="button" hidden>{x["mettre_a_jour"]}</button><div id="fur"></div><div id="vo" hidden></div>'
            f'<aside id="sb" aria-label="{y["arborescence"]}"><button id="sx" type="button">✕ {y["fermer"]}</button>'
            f'{depuis_serveur}'
            f'<label for="fq">{x["projet"]}</label><select id="fq">{"" if len(noms) == 1 else f"<option value={chr(34) * 2}>{choix}</option>"}{options}</select>'
            f'{gestion}'
            f'<div id="fn" hidden><p><b id="fd"></b></p>'
            f'<button id="fb" type="button">{x["importer"]}</button><div id="fl"></div><button id="ftb" type="button">{x["tableau"]}</button></div></aside>'
            + ("" if not self.canal else
               f'<dialog id="bd" aria-label="{html.escape(self.textes["bac_titre"])}"><button id="bx" type="button">✕ {y["fermer"]}</button>'
               f'<select aria-label="{x["projet"]}"></select>'
               f'<details id="bc" open><summary>{html.escape(self.textes["bac_titre"])}</summary>'
               f'<div id="bl"></div><button id="ba" type="button" hidden>{html.escape(self.textes["bac_ajouter"])}</button><input id="bi" type="file" multiple hidden></details></dialog>') +
            f'<div id="fz" hidden><div class="tf"><p><b id="ft"></b></p><div class="coin">'
            f'<button id="fa" type="button" aria-expanded="false" aria-controls="fm" aria-label="{y["actions"]}" title="{y["actions"]}">⋮</button><div class="menu" id="fm"><div>'
            f'<button id="fex" type="button" hidden>{html.escape(self.textes["canal_executer"])}</button><button id="fbc" type="button" hidden>{html.escape(self.textes["bac_ranger"])}</button><button id="fia" type="button" hidden>{x["ia"]}</button><button id="fcp" type="button">{x["copier"]}</button>'
            f'<button id="fdl" type="button">{x["telecharger"]}</button><button id="frp" type="button">{x["remplacer"]}</button><button id="frn" type="button">{x["renommer"]}</button><button id="fsu" type="button">{x["supprimer"]}</button><button id="fx" type="button">{y["fermer"]}</button></div></div></div></div>'
            '<div class="actions"><button type="button" class="zm" data-d="-2">A−</button><button type="button" class="zm" data-d="2">A+</button>'
            f'<button id="fed" type="button">{x["editer"]}</button><button id="fdb" type="button">{x["blocs"]}</button><button id="ffi" type="button">{x["fiche"]}</button></div>'
            '<pre id="fe" tabindex="0"></pre><textarea id="fs" rows="20" wrap="off" spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off" hidden></textarea><div id="fg" hidden></div></div>'
            '<input id="fi" type="file" multiple hidden><input id="fr" type="file" hidden></details>'
        ))
        if self.gestion and not public:      # dernier onglet
            try:
                from .page_gtk import onglet as onglet_gtk
            except ImportError:
                from page_gtk import onglet as onglet_gtk
        page = page.replace("__GTK__", onglet_gtk(self.textes) if self.gestion and not public else "")
        for cle in ("log", "log_vider", "titre", "code", "choisir", "envoyer", "telecharger", "afficher", "menu", "voir_code", "masquer_code"):
            page = page.replace(f"__{cle.upper()}__", html.escape(self.textes[cle]))
        js = json.dumps({**{k: v for k, v in self.textes.items() if k.startswith("param_")}, **{k: v for k, v in self.textes.items() if k.startswith("bac_")}, "profil_ok": self.textes["profil_ok"], **{k: self.textes[k] for k in ("serena_installee", "serena_admin_requis", "modeles_dossier")}, "profil_refus": self.textes["profil_refus"], "param_fermer": self.textes["fermer"], **{k: self.textes[k] for k in ("otp_titre", "otp_valider", "otp_faux", "attente", "traitement", "reste", "recu", "refus", "occupe", "echec", "projets", "bac", "vide", "voir_code", "maj_analyse", "maj_illisible", "maj_choisir", "maj_choisir_cible", "maj_vide",
                                                    "maj_cours", "maj_identiques", "maj_examen", "maj_nouveaux", "maj_modifies", "maj_rien", "maj_valider", "maj_annuler", "maj_ecrits", "maj_supprimes", "maj_commit",
                                                    "hors_ligne", "git_cours", "git_ok", "git_choisir", "serena_redemarre", "serena_maj", "serena_admin_seul", "depot_confirmer", "depot_public",
                                                    "installer_cours", "installer_ok", "installer_non_expose",
                                                    "creer_cours", "creer_ok", "creer_non_expose", "compte", "fermer", "liberer", "autres_adresses",
                                                    *(k for k in self.textes if k.startswith(("sa_", "ms_", "op_", "cl_", "fp_", "ia_", "canal_", "bac_", "notif_", "inv_", "majg_"))))}}).replace("<", "\\u003c")
        page = page.replace("__LOGO__", '<img class="serena" src="/logo.png" alt="Serena">' if LOGO.is_file() else "")
        if not self.code.isdigit():
            page = page.replace(' inputmode="numeric" maxlength="__LONGUEUR__"', ' autocapitalize="none" spellcheck="false" maxlength="__LONGUEUR__"')
        page = page.replace("__LONGUEUR__", str(len(self.code)))
        return page.replace("__JS__", js)

    def _bloc_maj_depot(self) -> str:
        """Carte « Mettre à jour depuis un dépôt Git » de l'onglet Git ; le projet est celui choisi en tête d'onglet."""
        try:
            try:
                from ..maj_depot import reglages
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
        """Aucun projet n'est écarté : ni retrait passé, ni échec précédent (retenté à chaque demande)."""
        try:
            dossier, base = self.partages["projets"], Path(self.projets).resolve()
            exportes = {_origine_zip(dossier / n) for n, _t in lister(dossier) if n.endswith(".zip")}
            for projet in sorted(base.iterdir()):
                try:      # un projet illisible n'empêche pas les autres
                    if not projet.name.startswith(".") and projet.is_dir() and str(projet) not in exportes:
                        exporter_projet(projet, dossier)
                except Exception as exc:
                    self.sur_erreur(exc)
        except OSError as exc:
            self.sur_erreur(exc)

    def demarrer(self):
        threading.Thread(target=self._http.serve_forever, daemon=True).start()
        self.exposer_projets()
        # relais prêts dès le démarrage : les autres appareils n'attendent pas que quelqu'un ouvre la page
        for nom in page_appli.DECALAGE:
            if getattr(self, nom, None) and not self.public:
                try:
                    self.relayer(nom)
                except OSError as exc:
                    self.sur_erreur(exc)

    def relayer(self, nom: str) -> int:
        return page_appli.relayer(self, nom)

    def porte_tor(self, nom: str) -> int:
        return page_appli.porte_tor(self, nom)

    def _fermer_relais(self):
        for relais in self.relais.values():
            relais.fermer()
        self.relais.clear()

    def fermer(self):
        self._fermer_relais()
        self._http.server_close()      # jamais démarré : libère seulement le port

    def arreter(self):
        shutil.rmtree(self.prets, ignore_errors=True)
        self._fermer_relais()
        self._http.shutdown()
        self._http.server_close()
