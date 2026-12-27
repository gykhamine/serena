"""super_admin_dialog — dialogue « Super administrateur » : création selon le modèle utilisateur du projet et gestion des comptes
(logique : widgets/super_admin.py, sans GTK)."""
import secrets, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...i18n import t, tf
from ...config import set_margins, enable_window_controls
from ..responsive import buttons_as_list
from .. import super_admin as SA

_P = "widgets/control_panel/super_admin_dialog.py:"


class SuperAdminMixin:
    """Méthodes de ControlPanel : création et gestion des super administrateurs."""

    def _show_createsuperuser_dialog(self, *_):
        mp = self._manage_path()
        if not mp: return self.show_toast(t("widgets/control_panel/django_commands.py:434:29"))
        python = self._py_projet()
        dlg = Gtk.Dialog(title=t(_P + "titre"), transient_for=self.get_root()); self._arm_dialog(dlg)
        dlg.set_default_size(520, 620); enable_window_controls(dlg, t(_P + "titre"))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); set_margins(box, 16)
        dlg.get_content_area().append(Gtk.ScrolledWindow(child=box, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        etat = Gtk.Label(xalign=0, wrap=True, selectable=True)
        base = {"nom": "default"}

        def lancer(demande, apres):
            box.set_sensitive(False); etat.set_text(t(_P + "patientez"))
            demande["base"] = base["nom"]
            def _thread():
                rep = SA.appeler(python, mp, demande)
                def _fin():
                    box.set_sensitive(True)
                    err = rep.get("erreur")
                    etat.set_text(tf(_P + "erreur", t(_P + err) if err in ("dernier", "base_injoignable") else err) if err else "")
                    if not err: apres(rep)
                    return False
                GLib.idle_add(_fin)
            threading.Thread(target=_thread, daemon=True).start()

        def recharger(message=""):
            def _apres(infos):
                construire(infos); etat.set_text(message)
            lancer({"action": "infos"}, _apres)

        def reussi(cle, nom):
            message = tf(_P + cle, nom)
            self.terminal._log(message); self.show_toast(message); recharger(message)

        def titre(cle):
            return Gtk.Label(label=t(_P + cle), xalign=0, css_classes=["heading"])

        def bouton(cle, action, classe=None):
            b = Gtk.Button(label=t(_P + cle))
            if classe: b.add_css_class(classe)
            b.connect("clicked", action); return b

        def mots_de_passe(parent):
            a = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t(_P + "mdp"))
            b = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t(_P + "confirmer"))
            sans = Gtk.CheckButton(label=t(_P + "sans_validation"))
            def generer(*_):
                mdp = secrets.token_urlsafe(18); a.set_text(mdp); b.set_text(mdp)
            for w in (a, b, bouton("generer", generer), sans): parent.append(w)
            def lire():
                if not a.get_text() or a.get_text() != b.get_text():
                    etat.set_text(t("widgets/control_panel/django_commands.py:366:52")); return None
                return {"mdp": a.get_text(), "sans_validation": sans.get_active()}
            return lire

        def formulaire_creation(infos):
            box.append(titre("nouveau"))
            saisies = {}
            for c in infos["champs"]:
                box.append(Gtk.Label(label=f"{c['libelle']} ({c['nom']})", xalign=0))
                if c["choix"]:
                    w = Gtk.DropDown.new_from_strings([l for _v, l in c["choix"]])
                    saisies[c["nom"]] = lambda w=w, ch=c["choix"]: ch[w.get_selected()][0]
                elif c["type"] == "BooleanField":
                    w = Gtk.CheckButton()
                    saisies[c["nom"]] = lambda w=w: "True" if w.get_active() else "False"
                else:
                    w = Gtk.Entry(placeholder_text=c["type"])
                    saisies[c["nom"]] = lambda w=w: w.get_text().strip()
                box.append(w)
            lire_mdp = mots_de_passe(box)
            if infos["regles"]:
                box.append(Gtk.Label(label="\n".join(infos["regles"]), xalign=0, wrap=True, css_classes=["dim-label"]))
            def creer(*_):
                mdp = lire_mdp()
                if mdp is None: return
                valeurs = {n: lire() for n, lire in saisies.items()}
                if not all(valeurs.values()):
                    etat.set_text(t(_P + "champs_requis")); return
                lancer({"action": "creer", "valeurs": valeurs, **mdp}, lambda r: reussi("cree", r["nom"]))
            box.append(bouton("creer", creer, "suggested-action"))

        def fiche(a):
            exp = Gtk.Expander(label=f"{a['nom']}  {a['email']}" + ("" if a["actif"] else f"  ({t(_P + 'inactif')})"))
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_start=12, margin_top=8)
            email = Gtk.Entry(text=a["email"], placeholder_text="email"); v.append(email)
            actif = Gtk.CheckButton(label=t(_P + "actif"), active=a["actif"])
            staff = Gtk.CheckButton(label=t(_P + "staff"), active=a["staff"])
            superu = Gtk.CheckButton(label=t(_P + "superuser"), active=True)
            for w in (actif, staff, superu): v.append(w)
            def enregistrer(*_):
                d = {"action": "modifier", "pk": a["pk"], "actif": actif.get_active(), "staff": staff.get_active(), "superuser": superu.get_active()}
                if email.get_text().strip() != a["email"]: d["email"] = email.get_text().strip()
                lancer(d, lambda r: reussi("modifie", r["nom"]))
            v.append(bouton("enregistrer", enregistrer, "suggested-action"))
            lire_mdp = mots_de_passe(v)
            def changer(*_):
                mdp = lire_mdp()
                if mdp is not None:
                    lancer({"action": "mot_de_passe", "pk": a["pk"], **mdp}, lambda r: reussi("mdp_change", r["nom"]))
            v.append(bouton("changer_mdp", changer))
            arme = []
            def supprimer(btn):
                if not arme:  # premier clic : demande de confirmation
                    arme.append(True); btn.set_label(tf(_P + "confirmer_suppression", a["nom"])); return
                lancer({"action": "supprimer", "pk": a["pk"]}, lambda r: reussi("supprime", r["nom"]))
            v.append(bouton("supprimer", supprimer, "destructive-action"))
            exp.set_child(v); return exp

        def construire(infos):
            enfant = box.get_first_child()
            while enfant:
                suivant = enfant.get_next_sibling(); box.remove(enfant); enfant = suivant
            box.append(etat)
            box.append(Gtk.Label(label=tf(_P + "modele", infos["modele"]), xalign=0, css_classes=["dim-label"]))
            if len(infos["bases"]) > 1:
                box.append(titre("base"))
                choix = Gtk.DropDown.new_from_strings(infos["bases"])
                choix.set_selected(infos["bases"].index(base["nom"]))
                def changer_base(w, _p):
                    base["nom"] = infos["bases"][w.get_selected()]; recharger()
                choix.connect("notify::selected", changer_base); box.append(choix)
            formulaire_creation(infos)
            box.append(titre("existants"))
            if not infos["admins"]: box.append(Gtk.Label(label=t(_P + "aucun"), xalign=0))
            for a in infos["admins"]: box.append(fiche(a))
            buttons_as_list(box)

        def migrer(*_):
            dlg.destroy()
            self._run_cmd([python, str(mp), "migrate", "--database", base["nom"]], cwd=str(mp.parent), retract=True)

        # Avant le premier chargement (ou s'il échoue : tables absentes…), « migrate » et « réessayer » restent disponibles.
        box.append(etat); box.append(bouton("reessayer", lambda *_: recharger())); box.append(bouton("migrer", migrer))
        dlg.present(); recharger()
