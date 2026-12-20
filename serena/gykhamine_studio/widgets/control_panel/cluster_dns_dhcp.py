"""cluster_dns_dhcp — DNS + DHCP du cluster Agent GY : un dnsmasq dédié, géré et lancé depuis le Control Panel.

Toute la logique (validation, fichiers dnsmasq, lecture des baux) est dans `cluster_reseau.py`, testée sans GTK.
Ici : l'interface (réglages, nœuds du cluster, baux en cours), le démarrage et l'arrêt.

* dnsmasq est ouvert en root (ports 53/67) puis passe au compte de l'utilisateur : il lit le dossier de travail et se
  recharge (SIGHUP) sans aucun droit. Seul le démarrage demande pkexec/sudo ; arrêt et rechargement n'en ont pas besoin.
* Les noms et les adresses fixes sont dans deux fichiers relus à chaud : modifier un nœud ou en promouvoir un
  (rôle `db-ecriture` d'un réplica) ne coupe ni le DNS ni les baux. Un changement de réglage relance dnsmasq.
* Un DHCP sur un réseau qui en a déjà un (box, routeur) crée des conflits : confirmation avant le premier démarrage
  de chaque interface / plage, et le serveur n'écoute que sur l'interface choisie (`bind-interfaces`)."""
import getpass, grp, ipaddress, os, re, shutil, signal, subprocess, threading, time
from datetime import datetime
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

from ... import cluster_reglages as cg, cluster_reseau as cr, cluster_roles as cro, cluster_ssh as cs
from ...config import enable_window_controls, set_margins, work_subdir
from ...database import save_config
from ...i18n import t, tf
from ...ui_icons import tab_label_box

_K = "cluster_dns_dhcp.py:"        # préfixe des clés i18n
_CONF = "gykhamine-cluster-dns.conf"   # nom reconnu par le voyant (pgrep -f)


def _ip_interface(iface: str):
    """`192.168.1.10/24` (ou adresse IPv6 globale) de l'interface, ou None."""
    try:
        sortie = subprocess.run(["ip", "-o", "addr", "show", "dev", iface], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"inet (\d+\.\d+\.\d+\.\d+/\d+)", sortie) or re.search(r"inet6 ((?!fe80)[0-9a-f:]+/\d+)", sortie)   # IPv4 d'abord, sinon IPv6 globale
    return m.group(1) if m else None


def _interfaces():
    try:
        return sorted(n for n in os.listdir("/sys/class/net") if n != "lo" and not n.startswith(("veth", "docker", "br-", "virbr")))
    except OSError:
        return []


class ClusterDnsDhcpMixin:
    """Méthodes de ControlPanel : DNS + DHCP du cluster (dnsmasq dédié)."""

    # ── Données et fichiers ──────────────────────────────────────────────────
    def _cd_dossier(self):
        return work_subdir("cluster_dns")

    def _cd_ssh_dossier(self):
        return work_subdir("cluster_ssh")

    def _cd_lire(self):
        cfg = self.get_config()
        return {**cr.DEFAUTS, **(cfg.get("cluster_dns") or {})}, [dict(n) for n in (cfg.get("cluster_noeuds") or [])]

    def _cd_enregistrer(self, reglages, noeuds):
        cfg = dict(self.get_config())
        cfg["cluster_dns"], cfg["cluster_noeuds"] = reglages, noeuds
        save_config(cfg)

    def _cd_ecrire(self, reglages, noeuds):
        """Valide puis écrit les trois fichiers. -> (messages d'erreur, chemin du .conf, .conf modifié ?)"""
        iface = (reglages.get("interface") or "").strip()
        err = cr.valider(reglages, noeuds, _ip_interface(iface) if iface else None)
        if err:
            return [tf(c, *a) for c, a in err], None, False
        d = self._cd_dossier()
        txt = cr.fichiers(reglages, noeuds, str(d), getpass.getuser(), grp.getgrgid(os.getgid()).gr_name,
                         exclus=reglages.get("exclus") or ())
        ancien = (d / _CONF).read_text(encoding="utf-8") if (d / _CONF).is_file() else None
        for nom, cle in ((_CONF, "conf"), ("hosts", "hosts"), ("dhcp-hosts", "dhcp_hosts")):
            (d / nom).write_text(txt[cle], encoding="utf-8")
        return [], d / _CONF, ancien is not None and ancien != txt["conf"]

    def _cd_pid(self):
        """PID de notre dnsmasq (0 s'il ne tourne pas)."""
        try:
            pid = int((self._cd_dossier() / "dnsmasq.pid").read_text(encoding="utf-8").strip())
            os.kill(pid, 0)
            return pid
        except PermissionError:
            return pid
        except (OSError, ValueError):
            return 0

    # ── Démarrage, arrêt, rechargement ───────────────────────────────────────
    def _run_cluster_dns_start(self, *_):
        reglages, _n = self._cd_lire()
        signature = "|".join(str(reglages.get(k)) for k in ("interface", "plage_debut", "plage_fin"))
        if not reglages.get("dhcp_actif") or reglages.get("dhcp_confirme") == signature:
            return self._cd_demarrer()
        dlg = Adw.MessageDialog(transient_for=self.get_root(), heading=t(_K + "confirm_titre"),
                                body=tf(_K + "confirm_corps", reglages.get("interface"), reglages.get("plage_debut"), reglages.get("plage_fin")))
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t(_K + "annuler"))
        dlg.add_response("go", t(_K + "demarrer"))
        dlg.set_response_appearance("go", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def _rep(d, rep):
            d.close()
            if rep == "go":
                reglages["dhcp_confirme"] = signature
                self._cd_enregistrer(reglages, self._cd_lire()[1])
                self._cd_demarrer()
        dlg.connect("response", _rep)
        dlg.present()

    def demarrer_dns_dhcp_cluster(self):
        """Démarre le DNS + DHCP du cluster s'il ne tourne pas et si le DHCP a déjà été confirmé (étape d'automatisation de démarrage)."""
        reglages = self._cd_lire()[0]
        signature = "|".join(str(reglages.get(k)) for k in ("interface", "plage_debut", "plage_fin"))
        confirme = reglages.get("dhcp_confirme")
        if not self._cd_pid() and confirme and (not reglages.get("dhcp_actif") or confirme == signature):   # plage modifiée depuis la confirmation : on ne démarre pas seul
            self._cd_demarrer()

    def _cd_demarrer(self):
        reglages, noeuds = self._cd_lire()
        log = lambda m: GLib.idle_add(self.terminal._log, m)
        self.terminal._log(t(_K + "log_debut"))

        def _thread():
            try:
                binaire = shutil.which("dnsmasq")
                if not binaire:
                    log(t(_K + "absent"))
                    return GLib.idle_add(self.show_toast, t(_K + "absent_toast"))
                err, conf, _chg = self._cd_ecrire(reglages, noeuds)
                if err:
                    for e in err:
                        log("❌ " + e)
                    return GLib.idle_add(self.show_toast, tf(_K + "invalide", len(err)))
                test = subprocess.run([binaire, "--test", "-C", str(conf)], capture_output=True, text=True, timeout=10)
                if test.returncode:
                    log("❌ " + ((test.stderr or test.stdout).strip().splitlines() or ["?"])[-1][:200])
                    return GLib.idle_add(self.show_toast, t(_K + "conf_refusee"))
                self._cd_arreter_processus()
                r = self._priv([binaire, "-C", str(conf)])
                time.sleep(1)
                vivant = bool(self._cd_pid())
                GLib.idle_add(self._set_dot, "cluster_dns", vivant)
                if vivant:
                    GLib.idle_add(self.show_toast, t(_K + "demarre"))
                    log(tf(_K + "pret", reglages["interface"], reglages["domaine"]))
                else:
                    log("❌ " + ((r.stderr or r.stdout or t(_K + "pas_demarre")).strip().splitlines() or ["?"])[-1][:200])
                    GLib.idle_add(self.show_toast, t(_K + "pas_demarre"))
            except Exception as e:
                GLib.idle_add(self._set_dot, "cluster_dns", False)
                log(tf("ui.080", e))
        threading.Thread(target=_thread, daemon=True).start()

    def _cd_arreter_processus(self):
        """SIGTERM (le processus appartient à l'utilisateur) ; root seulement si dnsmasq tourne encore en root."""
        pid = self._cd_pid()
        if not pid:
            return
        try:
            os.kill(pid, signal.SIGTERM)
        except PermissionError:
            self._priv(["kill", str(pid)])
        for _ in range(30):
            if not self._cd_pid():
                return
            time.sleep(0.1)

    def _run_cluster_dns_stop(self, *_):
        self.terminal._log(t(_K + "log_arret"))

        def _thread():
            try:
                self._cd_arreter_processus()
                vivant = bool(self._cd_pid())
                GLib.idle_add(self._set_dot, "cluster_dns", vivant)
                GLib.idle_add(self.show_toast, t(_K + ("pas_arrete" if vivant else "arrete")))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    def _cd_appliquer(self, reglages, noeuds):
        """Enregistre puis applique : fichiers réécrits ; SIGHUP si seuls les nœuds ont changé, relance si un réglage a changé.
        -> messages d'erreur (liste vide = appliqué)."""
        err, _conf, change = self._cd_ecrire(reglages, noeuds)
        if err:
            return err
        self._cd_enregistrer(reglages, noeuds)
        pid = self._cd_pid()
        if pid and change:
            self._run_cluster_dns_start()
        elif pid:
            try:
                os.kill(pid, signal.SIGHUP)
            except OSError:
                self._priv(["kill", "-HUP", str(pid)])
            self.show_toast(t(_K + "recharge"))
        else:
            self.show_toast(t(_K + "enregistre"))
        return []

    # ── Dialogue ─────────────────────────────────────────────────────────────
    def _show_cluster_dns_dialog(self, *_):
        reglages, noeuds = self._cd_lire()
        dialog = Gtk.Dialog(title=t(_K + "titre"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t(_K + "titre"))
        dialog.set_default_size(980, 720)
        contenu = dialog.get_content_area()
        carnet = Gtk.Notebook(vexpand=True, hexpand=True)
        champs = {}
        self._cd_rangees = []
        lbl_etat = Gtk.Label(xalign=1, hexpand=True, wrap=True)

        # Réglages
        g = Gtk.Grid(column_spacing=10, row_spacing=10)
        set_margins(g, 16)
        ifaces = _interfaces()
        if reglages["interface"] and reglages["interface"] not in ifaces:
            ifaces.append(reglages["interface"])
        champs["interface"] = Gtk.DropDown.new_from_strings(ifaces or [""])
        if reglages["interface"] in ifaces:
            champs["interface"].set_selected(ifaces.index(reglages["interface"]))
        lbl_ip = Gtk.Label(xalign=0, css_classes=["dim-label"])
        iface_sel = lambda: (ifaces[champs["interface"].get_selected()] if ifaces else "")

        def _maj_ip(*_a):
            lbl_ip.set_text(_ip_interface(iface_sel()) or t(_K + "sans_ip"))
        champs["interface"].connect("notify::selected", _maj_ip)
        _maj_ip()
        lignes = [("interface", "l_interface", champs["interface"], None), ("", "", lbl_ip, None)]
        for cle, lib, tip in (("domaine", "l_domaine", "t_domaine"), ("amont", "l_amont", "t_amont"),
                              ("plage_debut", "l_debut", None), ("plage_fin", "l_fin", None),
                              ("bail", "l_bail", "t_bail"), ("passerelle", "l_passerelle", "t_passerelle"),
                              ("pxe_dossier", "l_pxe_dossier", "t_pxe_dossier"), ("pxe_bios", "l_pxe_bios", None), ("pxe_efi", "l_pxe_efi", None)):
            e = Gtk.Entry(text=str(reglages.get(cle) or ""), hexpand=True)
            if tip:
                e.set_tooltip_text(t(_K + tip))
            champs[cle] = e
            lignes.append((cle, lib, e, tip))
        for cle, lib in (("dns_actif", "l_dns"), ("dhcp_actif", "l_dhcp"), ("autoritaire", "l_autoritaire"), ("pxe_actif", "l_pxe")):
            champs[cle] = Gtk.Switch(active=bool(reglages.get(cle)), halign=Gtk.Align.START)
            lignes.append((cle, lib, champs[cle], None))
        champs["autoritaire"].set_tooltip_text(t(_K + "t_autoritaire"))
        for r, (_c, lib, w, _t) in enumerate(lignes):
            if lib:
                g.attach(Gtk.Label(label=t(_K + lib), xalign=0), 0, r, 1, 1)
            g.attach(w, 1, r, 1, 1)
        btn_plage = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t(_K + "t_plage_auto"), halign=Gtk.Align.START)

        def _plage_auto(*_a):
            p = cr.reseau_par_defaut(_ip_interface(iface_sel()) or "")
            for k in ("plage_debut", "plage_fin"):
                champs[k].set_text(p.get(k, champs[k].get_text()))
        btn_plage.connect("clicked", _plage_auto)
        g.attach(btn_plage, 2, 4, 1, 2)
        carnet.append_page(g, tab_label_box("preferences-system-network-symbolic", t(_K + "onglet_reglages")))

        # Nœuds
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(boite, 16)
        boite.append(Gtk.Label(label=t(_K + "aide_noeuds"), xalign=0, wrap=True, css_classes=["dim-label"]))
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        defil = Gtk.ScrolledWindow(vexpand=True, child=liste)
        boite.append(defil)

        def _ajouter(n=None):
            n = n or {}
            ligne = Gtk.Box(spacing=6)
            nom = Gtk.Entry(text=n.get("nom", ""), placeholder_text=t(_K + "ph_nom"), hexpand=True)
            ip = Gtk.Entry(text=n.get("ip", ""), placeholder_text="192.168.1.11")
            mac = Gtk.Entry(text=n.get("mac", ""), placeholder_text="aa:bb:cc:dd:ee:ff", tooltip_text=t(_K + "t_mac"))
            role = Gtk.DropDown.new_from_strings(list(cr.ROLES))
            role.set_selected(cr.ROLES.index(n["role"]) if n.get("role") in cr.ROLES else len(cr.ROLES) - 1)
            role.set_tooltip_text(t(_K + "t_role"))
            sup = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t(_K + "supprimer"))
            rangee = {"ligne": ligne, "nom": nom, "ip": ip, "mac": mac, "role": role}
            sup.connect("clicked", lambda *_a: (liste.remove(ligne), self._cd_rangees.remove(rangee)))
            for w in (nom, ip, mac, role, sup):
                ligne.append(w)
            liste.append(ligne)
            self._cd_rangees.append(rangee)
        for n in noeuds:
            _ajouter(n)
        btn_add = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t(_K + "ajouter"), halign=Gtk.Align.START)
        btn_add.connect("clicked", lambda *_a: _ajouter())
        boite.append(btn_add)
        carnet.append_page(boite, tab_label_box("network-workgroup-symbolic", t(_K + "onglet_noeuds")))

        # Baux
        bauxbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(bauxbox, 16)
        liste_baux = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        bauxbox.append(Gtk.ScrolledWindow(vexpand=True, child=liste_baux))

        def _baux(*_a):
            while (c := liste_baux.get_first_child()) is not None:
                liste_baux.remove(c)
            f = self._cd_dossier() / "dnsmasq.leases"
            baux = cr.lire_baux(f.read_text(encoding="utf-8", errors="replace") if f.is_file() else "")
            saisis = [{"ip": x["ip"].get_text().strip(), "mac": x["mac"].get_text()} for x in self._cd_rangees]
            inc = {b["mac"] for b in cr.inconnus(baux, saisis)}
            if inc:
                liste_baux.append(Gtk.Label(label=tf(_K + "n_inconnus", len(inc)), xalign=0, css_classes=["heading"]))
            if not baux:
                liste_baux.append(Gtk.Label(label=t(_K + "aucun_bail"), xalign=0, css_classes=["dim-label"]))
            for b in baux:
                fin = t(_K + "sans_fin") if not b["fin"] else datetime.fromtimestamp(b["fin"]).strftime("%Y-%m-%d %H:%M")
                ligne = Gtk.Box(spacing=10)
                ligne.append(Gtk.Label(label=f"{b['ip']}   {b['mac']}   {b['nom'] or '—'}   {fin}", xalign=0, hexpand=True, selectable=True))
                if b["mac"] in inc:
                    res = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t(_K + "t_reserver"))
                    res.connect("clicked", lambda *_x, b=b: (_ajouter(cr.proposition(b, [{"nom": x["nom"].get_text()} for x in self._cd_rangees])), carnet.set_current_page(1), _baux()))
                    ligne.append(res)
                liste_baux.append(ligne)
        btn_baux = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t(_K + "actualiser"), halign=Gtk.Align.START)
        btn_baux.connect("clicked", _baux)
        bauxbox.append(btn_baux)
        _baux()
        carnet.append_page(bauxbox, tab_label_box("document-properties-symbolic", t(_K + "onglet_baux")))

        # Santé
        sante = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(sante, 16)
        liste_s = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sante.append(Gtk.ScrolledWindow(vexpand=True, child=liste_s))
        dernier = []

        def _afficher(res):
            dernier[:] = res
            while (c := liste_s.get_first_child()) is not None:
                liste_s.remove(c)
            for r in res:
                ico = {True: "emblem-ok-symbolic", False: "dialog-error-symbolic", None: "dialog-question-symbolic"}[r["ok"]]
                ports = "  ".join(f"{p} {'ok' if v else '--'}" for p, v in r["ports"].items())
                ligne = Gtk.Box(spacing=10)
                ligne.append(Gtk.Image(icon_name=ico))
                ligne.append(Gtk.Label(label=f"{r['nom']}   {r['role']}   {ports}", xalign=0, hexpand=True, selectable=True))
                if r["nom"] in (reglages.get("exclus") or []):
                    ligne.append(Gtk.Label(label=t(_K + "retire"), css_classes=["dim-label"]))
                liste_s.append(ligne)

        def _sonder(*_a):
            n = _collecter()[1]
            threading.Thread(target=lambda: GLib.idle_add(_afficher, cr.sonder(n)), daemon=True).start()

        def _retirer(*_a):
            r, n = _collecter()
            r["exclus"] = cr.a_retirer(n, dernier)      # liste vide = tous remis dans les noms de rôle
            reglages["exclus"] = r["exclus"]
            err = self._cd_appliquer(r, n)
            lbl_etat.set_text("\n".join(err) if err else tf(_K + "retires", len(r["exclus"])))
            lbl_etat.set_css_classes(["error"] if err else ["success"])
            _afficher(dernier)
        barre_s = Gtk.Box(spacing=8, halign=Gtk.Align.START)
        btn_s = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t(_K + "t_sonder"))
        btn_s.connect("clicked", _sonder)
        btn_r = Gtk.Button(icon_name="list-remove-symbolic", tooltip_text=t(_K + "t_retirer"))
        btn_r.connect("clicked", _retirer)
        btn_repl = Gtk.Button(icon_name="emblem-synchronizing-symbolic", tooltip_text=t(_K + "t_repl"))

        def _repl(*_a):
            u, p, d = _acces()
            n = _collecter()[1]
            ex = lambda nd, cmd: cs.executer(d, nd["ip"], u, (["sudo", "-n"] if u != "root" else []) + cmd, p, 20)
            _tache(lambda: [journal(tf(_K + ("repl_ok" if x["ok"] else "repl_ko"), x["nom"], x["detail"])) for x in cro.sonde_replication(n, ex)])
        btn_repl.connect("clicked", _repl)
        barre_s.append(btn_s); barre_s.append(btn_r); barre_s.append(btn_repl)
        sante.append(barre_s)
        carnet.append_page(sante, tab_label_box("emblem-system-symbolic", t(_K + "onglet_sante")))

        # Accès SSH et installation par rôle
        acces = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(acces, 16)
        acces.append(Gtk.Label(label=t(_K + "aide_acces"), xalign=0, wrap=True, css_classes=["dim-label"]))
        haut = Gtk.Box(spacing=8)
        e_user = Gtk.Entry(text=str(reglages.get("ssh_utilisateur") or "root"), width_chars=12, tooltip_text=t(_K + "l_user_ssh"))
        e_port = Gtk.Entry(text=str(reglages.get("ssh_port") or 22), width_chars=6, tooltip_text=t(_K + "l_port_ssh"))
        e_mdp = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True, placeholder_text=t(_K + "ph_mdp_ssh"))
        for w in (e_user, e_port, e_mdp):
            haut.append(w)
        acces.append(haut)
        liste_a = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        journal = lambda m: GLib.idle_add(self.terminal._log, m)

        def _tache(f):
            def _w():
                try:
                    f()
                except Exception as e:
                    journal(tf(_K + "echec", e))
            threading.Thread(target=_w, daemon=True).start()

        def _acces():
            r = _collecter()[0]
            return r["ssh_utilisateur"], r["ssh_port"], self._cd_ssh_dossier()

        def _confirmer(titre, corps, action):
            dlg = Adw.MessageDialog(transient_for=dialog, heading=titre, body=corps)
            self._arm_dialog(dlg)
            dlg.add_response("cancel", t(_K + "annuler"))
            dlg.add_response("go", t(_K + "confirmer"))
            dlg.set_response_appearance("go", Adw.ResponseAppearance.DESTRUCTIVE)
            dlg.set_default_response("cancel")
            dlg.set_close_response("cancel")
            dlg.connect("response", lambda d, rep: (d.close(), action() if rep == "go" else None))
            dlg.present()

        def _tester(n):
            u, p, d = _acces()

            def _f():
                ok, m = cs.tester(d, n["ip"], u, p)
                journal(tf(_K + ("acces_ok" if ok else "acces_ko"), n["nom"], m[-200:]))
            _tache(_f)

        def _installer(n):
            noeuds = _collecter()[1]
            regl = _roles_enregistrer()   # réglages de l'onglet « Services » : validés, mémorisés, appliqués
            if regl is None:
                return
            cfg = dict(self.get_config())
            sec = cro.secrets(cfg.get("cluster_secrets"))
            if sec != cfg.get("cluster_secrets"):
                cfg["cluster_secrets"] = sec
                save_config(cfg)
            ipi = _ip_interface(iface_sel())
            etapes, err = cro.plan_role(n, noeuds, str(ipaddress.ip_interface(ipi).network) if ipi else "", sec, cfg, regl)
            if err:
                return journal("\n".join(tf(c, *a) for c, a in err))
            u, p, d = _acces()

            def _j(e, code, m):
                journal(f"{tf(e['titre'][0], *e['titre'][1])} : " + (t(_K + "ok") if code == 0 else m[-300:]))

            def _go():
                def _f():
                    ok = cro.appliquer(etapes, lambda cmd, ent: cs.executer(d, n["ip"], u, cmd, p, 900, ent), _j, u != "root")
                    journal(tf(_K + ("install_ok" if ok else "install_ko"), n["nom"], n["role"]))
                _tache(_f)
            _confirmer(t(_K + "confirm_install_titre"), tf(_K + "confirm_install_corps", n["nom"], n["role"], len(etapes)), _go)

        def _promouvoir(n):
            r, noeuds = _collecter()
            u, p, d = _acces()

            def _fin():
                nouveaux = cro.apres_promotion(noeuds, n["nom"])
                for x in self._cd_rangees:       # les rôles affichés suivent, sinon un Enregistrer ultérieur les écraserait
                    nr = next((m["role"] for m in nouveaux if m["nom"] == x["nom"].get_text().strip().lower()), None)
                    if nr in cr.ROLES:
                        x["role"].set_selected(cr.ROLES.index(nr))
                _enregistrer()
                journal(tf(_K + "promo_ok", n["nom"]))

            def _go():
                def _f():
                    code, m = cs.executer(d, n["ip"], u, (["sudo", "-n"] if u != "root" else []) + cro.etape_promotion()["cmd"], p, 120)
                    if code or "t" not in m.split():
                        return journal(tf(_K + "promo_ko", n["nom"], m[-200:]))
                    for a in (x for x in noeuds if x.get("role") == "db-ecriture" and x["nom"] != n["nom"]):
                        e = cro.etape_rattacher(n["ip"], cro.secrets(self.get_config().get("cluster_secrets")).get("pg_repl", ""), self.get_config().get("cluster_reglages_roles"))
                        c2, m2 = cs.executer(d, a["ip"], u, (["sudo", "-n"] if u != "root" else []) + e["cmd"], p, 600, e["entree"])
                        journal(tf(_K + ("cle_ok" if c2 == 0 else "cle_ko"), a["nom"], m2[-200:]))
                    GLib.idle_add(_fin)
                _tache(_f)
            _confirmer(t(_K + "confirm_promo_titre"), tf(_K + "confirm_promo_corps", n["nom"]), _go)

        def _maj_acces(*_a):
            while (c := liste_a.get_first_child()) is not None:
                liste_a.remove(c)
            for n in _collecter()[1]:
                ligne = Gtk.Box(spacing=8)
                ligne.append(Gtk.Label(label=f"{n['nom']}   {n['ip']}   {n['role']}", xalign=0, hexpand=True))
                actions = [("network-transmit-receive-symbolic", "t_test", _tester)]
                if n["role"] in cro.PORTS:
                    actions.append(("system-software-install-symbolic", "t_installer", _installer))
                if n["role"] == "db-lecture":
                    actions.append(("go-up-symbolic", "t_promouvoir", _promouvoir))
                for icone, tip, action in actions:
                    b = Gtk.Button(icon_name=icone, tooltip_text=t(_K + tip))
                    b.connect("clicked", lambda *_x, n=n, action=action: action(n))
                    ligne.append(b)
                liste_a.append(ligne)

        def _generer(*_a):
            _tache(lambda: journal(tf(_K + "cle_prete", str(cs.generer_cle(self._cd_ssh_dossier())))))

        def _distribuer(*_a):
            u, p, d = _acces()
            mdp, noeuds = e_mdp.get_text(), _collecter()[1]

            def _f():
                cs.generer_cle(d)
                for n in noeuds:
                    code, m = cs.distribuer_mdp(d, n["ip"], u, mdp, p)
                    journal(tf(_K + ("cle_ok" if code == 0 else "cle_ko"), n["nom"], m[-200:]))
                    if code:
                        journal(cs.ligne_publique(d))
            _tache(_f)
        barre_a = Gtk.Box(spacing=8, halign=Gtk.Align.START)
        for icone, tip, action in (("dialog-password-symbolic", "t_cle", _generer), ("send-to-symbolic", "t_cle_noeuds", _distribuer),
                                   ("view-refresh-symbolic", "actualiser", _maj_acces)):
            b = Gtk.Button(icon_name=icone, tooltip_text=t(_K + tip))
            b.connect("clicked", action)
            barre_a.append(b)
        acces.append(barre_a)
        acces.append(Gtk.ScrolledWindow(vexpand=True, child=liste_a))
        carnet.append_page(acces, tab_label_box("network-server-symbolic", t(_K + "onglet_acces")))
        carnet.connect("switch-page", lambda _c, page, _n: _maj_acces() if page is acces else None)

        # Services : réglages éditables de chaque rôle (schéma, valeurs par défaut et contrôles : cluster_reglages.py)
        regl_roles = self.get_config().get("cluster_reglages_roles") or {}
        champs_srv = {}
        srv = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(srv, 16)
        srv.append(Gtk.Label(label=t(_K + "aide_services"), xalign=0, wrap=True, css_classes=["dim-label"]))
        grille_s = Gtk.Grid(column_spacing=10, row_spacing=8)
        lg = 0
        for section in cg.SECTIONS:
            grille_s.attach(Gtk.Label(label=t(cg.P + "s_" + section), xalign=0, css_classes=["heading"], margin_top=8), 0, lg, 2, 1)
            lg += 1
            valeurs = cg.lire(regl_roles, section)
            for cle, typ, defaut, contr in cg.SCHEMA[section]:
                if typ == "bool":
                    w = Gtk.Switch(active=bool(valeurs[cle]), halign=Gtk.Align.START)
                elif typ == "choix":
                    w = Gtk.DropDown.new_from_strings(list(contr))
                    w.set_selected(list(contr).index(valeurs[cle]))
                else:
                    w = Gtk.Entry(text=str(valeurs[cle]), hexpand=True)
                w.set_tooltip_text(tf(cg.P + "defaut", str(defaut)))
                champs_srv[(section, cle)] = (typ, contr, w)
                grille_s.attach(Gtk.Label(label=t(cg.P + f"l_{section}_{cle}"), xalign=0), 0, lg, 1, 1)
                grille_s.attach(w, 1, lg, 1, 1)
                lg += 1
        srv.append(Gtk.ScrolledWindow(vexpand=True, child=grille_s))

        def _roles_valeurs():
            sortie = {}
            for (section, cle), (typ, contr, w) in champs_srv.items():
                v = w.get_active() if typ == "bool" else list(contr)[w.get_selected()] if typ == "choix" else w.get_text().strip()
                sortie.setdefault(section, {})[cle] = v
            return sortie

        def _roles_enregistrer(*_a):
            """Valide (cluster_reglages.valider) puis mémorise ; None si une valeur est refusée (rien n'est écrit)."""
            v = _roles_valeurs()
            err = cg.valider(v)
            lbl_etat.set_text("\n".join(tf(c, *a) for c, a in err) if err else t(_K + "services_ok"))
            lbl_etat.set_css_classes(["error"] if err else ["success"])
            if err:
                return None
            cfg = dict(self.get_config())
            cfg["cluster_reglages_roles"] = v
            save_config(cfg)
            self.get_config()["cluster_reglages_roles"] = v   # la config vivante suit (Django, installation des rôles)
            return v

        def _roles_defauts(*_a):
            for (section, cle), (typ, contr, w) in champs_srv.items():
                d = cg.defauts(section)[cle]
                if typ == "bool":
                    w.set_active(bool(d))
                elif typ == "choix":
                    w.set_selected(list(contr).index(d))
                else:
                    w.set_text(str(d))
        barre_srv = Gtk.Box(spacing=8, halign=Gtk.Align.START)
        b_srv_ok = Gtk.Button(icon_name="document-save-symbolic", css_classes=["suggested-action"], tooltip_text=t(_K + "t_services_enregistrer"))
        b_srv_ok.connect("clicked", _roles_enregistrer)
        b_srv_def = Gtk.Button(icon_name="edit-undo-symbolic", tooltip_text=t(_K + "t_services_defauts"))
        b_srv_def.connect("clicked", _roles_defauts)
        barre_srv.append(b_srv_ok)
        barre_srv.append(b_srv_def)
        srv.append(barre_srv)
        carnet.append_page(srv, tab_label_box("preferences-other-symbolic", t(_K + "onglet_services")))
        contenu.append(carnet)

        # Barre d'actions
        barre = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        set_margins(barre, 10)
        barre.append(lbl_etat)

        def _collecter():
            r = dict(reglages)
            for k in ("domaine", "amont", "plage_debut", "plage_fin", "bail", "passerelle", "pxe_dossier", "pxe_bios", "pxe_efi"):
                r[k] = champs[k].get_text().strip()
            for k in ("dns_actif", "dhcp_actif", "autoritaire", "pxe_actif"):
                r[k] = champs[k].get_active()
            r["ssh_utilisateur"] = e_user.get_text().strip() or "root"
            r["ssh_port"] = int(e_port.get_text()) if e_port.get_text().strip().isdigit() else 22
            r["interface"] = iface_sel()
            n = [{"nom": x["nom"].get_text().strip().lower(), "ip": x["ip"].get_text().strip(),
                  "mac": cr.mac(x["mac"].get_text()) or x["mac"].get_text().strip(), "role": cr.ROLES[x["role"].get_selected()]}
                 for x in self._cd_rangees]
            return r, n

        def _enregistrer(*_a):
            r, n = _collecter()
            err = self._cd_appliquer(r, n)
            lbl_etat.set_text("\n".join(err) if err else t(_K + "applique"))
            lbl_etat.set_css_classes(["error"] if err else ["success"])
        btn_ok = Gtk.Button(icon_name="document-save-symbolic", css_classes=["suggested-action"], tooltip_text=t(_K + "t_appliquer"))
        btn_ok.connect("clicked", _enregistrer)
        btn_go = Gtk.Button(icon_name="media-playback-start-symbolic", css_classes=["ctrl-btn-start"], tooltip_text=t(_K + "demarrer"))
        btn_go.connect("clicked", lambda *_a: (_enregistrer(), self._run_cluster_dns_start()) if not self._cd_pid() else _enregistrer())
        btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic", css_classes=["ctrl-btn-stop"], tooltip_text=t(_K + "arreter"))
        btn_stop.connect("clicked", lambda *_a: self._run_cluster_dns_stop())
        for b in (btn_ok, btn_go, btn_stop):
            barre.append(b)
        contenu.append(barre)
        dialog.present()
