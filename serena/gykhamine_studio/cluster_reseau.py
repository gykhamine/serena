"""cluster_reseau.py — DNS + DHCP du cluster Agent GY : toute la logique, sans GTK ni dnsmasq.

Un seul dnsmasq sert les deux rôles. Les nœuds du cluster (nom, adresse, MAC, rôle) vivent dans la
configuration de Studio ; trois fichiers en sortent :

* `dnsmasq.conf`  : réglages (interface, domaine, plage DHCP, DNS amont) — relu seulement au démarrage ;
* `hosts`         : noms DNS (`addn-hosts`) — le nom du nœud ET le nom de son rôle (`db-ecriture.cluster.local`
                    pointe vers le nœud qui écrit ; changer le rôle d'un nœud = promouvoir un réplica, sans toucher
                    aux réglages Django qui utilisent le nom du rôle) ;
* `dhcp-hosts`    : une adresse fixe par MAC (`dhcp-hostsfile`).
`hosts` et `dhcp-hosts` sont relus par un simple SIGHUP : appliquer un changement ne coupe ni le DNS ni les baux.

`valider()` rend la liste des problèmes sous forme (clé i18n, arguments) ; `fichiers()` rend les trois textes."""
from __future__ import annotations

import ipaddress
import re
import socket
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

ROLES = ("web", "db-ecriture", "db-lecture", "redis", "nfs", "autre")   # « autre » : pas de nom de rôle
_RE_ETIQUETTE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
_RE_MAC = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")
_RE_FICHIER = re.compile(r"^[A-Za-z0-9._/-]+$")
_RE_BAIL = re.compile(r"^(infinite|\d+[smhd]?)$")
_P = "cluster_reseau.py:"   # préfixe des clés i18n
PORTS = {"web": (80, 443, 8000), "db-ecriture": (5432,), "db-lecture": (5432,), "redis": (6379,), "nfs": (2049,)}   # sondes de santé

DEFAUTS = {
    "interface": "", "domaine": "cluster.local", "amont": "1.1.1.1, 8.8.8.8",
    "dns_actif": True, "dhcp_actif": False, "plage_debut": "", "plage_fin": "",
    "bail": "12h", "passerelle": "", "autoritaire": False,
    "pxe_actif": False, "pxe_dossier": "", "pxe_bios": "", "pxe_efi": "", "ssh_utilisateur": "root", "ssh_port": 22,
}


def mac(texte: str) -> str:
    """Adresse MAC normalisée `aa:bb:cc:dd:ee:ff` ('' si illisible)."""
    brut = re.sub(r"[^0-9a-fA-F]", "", texte or "")
    return ":".join(brut[i:i + 2] for i in range(0, 12, 2)).lower() if len(brut) == 12 else ""


def _ip(texte):
    try:
        return ipaddress.ip_address((texte or "").strip())
    except ValueError:
        return None


def _liste_ip(texte):
    return [p for p in re.split(r"[,\s;]+", texte or "") if p]


def reseau_par_defaut(iface_ip: str) -> dict:
    """Plage DHCP proposée pour une interface `192.168.1.10/24` : .100 à .200 du sous-réseau (ou le haut du
    sous-réseau s'il est petit). La passerelle n'est jamais devinée : vide, dnsmasq annonce le serveur lui-même.
    {} si l'adresse est illisible ou le sous-réseau trop petit / trop grand."""
    try:
        i = ipaddress.ip_interface(iface_ip)
    except ValueError:
        return {}
    if i.version != 4:      # plage DHCP : IPv4 seulement
        return {}
    hotes = list(i.network.hosts()) if i.network.num_addresses <= 1024 else []
    if len(hotes) < 20:
        return {}
    deb, fin = hotes[min(99, len(hotes) // 2)], hotes[min(199, len(hotes) - 2)]
    return {"plage_debut": str(deb), "plage_fin": str(fin)}


def valider(cfg: dict, noeuds: list, iface_ip: str | None = None) -> list:
    """Problèmes de la configuration : [(clé i18n, (arguments…)), …] ; vide = utilisable.
    `iface_ip` = adresse de l'interface (`192.168.1.10/24`) : sert à vérifier que tout est dans son sous-réseau."""
    err = []
    reseau = serveur = None
    if iface_ip:
        try:
            i = ipaddress.ip_interface(iface_ip)
            reseau, serveur = i.network, i.ip
        except ValueError:
            err.append((_P + "iface_ip", (iface_ip,)))
    if not (cfg.get("interface") or "").strip():
        err.append((_P + "iface", ()))
    elif iface_ip is None:
        err.append((_P + "iface_sans_ip", (cfg["interface"],)))
    dom = (cfg.get("domaine") or "").strip().lower()
    if not dom or not all(_RE_ETIQUETTE.match(e) for e in dom.split(".")):
        err.append((_P + "domaine", (dom,)))
    for a in _liste_ip(cfg.get("amont")):
        if _ip(a) is None:
            err.append((_P + "amont", (a,)))
    if not (cfg.get("dns_actif") or cfg.get("dhcp_actif")):
        err.append((_P + "rien", ()))
    if cfg.get("dhcp_actif"):
        deb, fin = _ip(cfg.get("plage_debut")), _ip(cfg.get("plage_fin"))
        if deb is None or fin is None or deb.version != 4 or fin.version != 4 or deb > fin:
            err.append((_P + "plage", (cfg.get("plage_debut"), cfg.get("plage_fin"))))
        else:
            if reseau and not (deb in reseau and fin in reseau):
                err.append((_P + "plage_hors", (str(reseau),)))
            elif serveur and serveur.version == 4 and deb <= serveur <= fin:
                err.append((_P + "plage_serveur", (str(serveur),)))
        if not _RE_BAIL.match((cfg.get("bail") or "").strip().lower()):
            err.append((_P + "bail", (cfg.get("bail"),)))
        if (cfg.get("passerelle") or "").strip() and _ip(cfg["passerelle"]) is None:
            err.append((_P + "passerelle", (cfg["passerelle"],)))
    if cfg.get("pxe_actif"):
        if not cfg.get("dhcp_actif"):
            err.append((_P + "pxe_dhcp", ()))
        if not (cfg.get("pxe_dossier") or "").strip().startswith("/"):
            err.append((_P + "pxe_dossier", (cfg.get("pxe_dossier"),)))
        fichiers_pxe = [(cfg.get(k) or "").strip() for k in ("pxe_bios", "pxe_efi")]
        if not any(fichiers_pxe):
            err.append((_P + "pxe_aucun", ()))
        err += [(_P + "pxe_fichier", (f,)) for f in fichiers_pxe if f and (not _RE_FICHIER.match(f) or ".." in f or f.startswith("/"))]
    for n in noeuds:
        nom = (n.get("nom") or "").strip().lower()
        if not _RE_ETIQUETTE.match(nom):
            err.append((_P + "nom", (nom,)))
        ip = _ip(n.get("ip"))
        if ip is None:
            err.append((_P + "noeud_ip", (nom, n.get("ip"))))
        elif reseau and ip.version == reseau.version and ip not in reseau:
            err.append((_P + "noeud_hors", (nom, str(ip), str(reseau))))
        elif serveur and ip == serveur:
            err.append((_P + "noeud_serveur", (nom,)))
        if (n.get("mac") or "").strip() and not mac(n["mac"]):
            err.append((_P + "mac", (nom, n["mac"])))
        if n.get("role", "autre") not in ROLES:
            err.append((_P + "role", (nom, n.get("role"))))
    for genre, cle in (("nom", lambda n: (n.get("nom") or "").strip().lower()),
                       ("ip", lambda n: str(_ip(n.get("ip")) or "")),
                       ("mac", lambda n: mac(n.get("mac")))):
        for valeur, k in Counter(cle(n) for n in noeuds).items():
            if valeur and k > 1:
                err.append((_P + "doublon_" + genre, (valeur,)))
    return list(dict.fromkeys(err))


def fichiers(cfg: dict, noeuds: list, dossier: str, utilisateur: str = "", groupe: str = "", exclus=()) -> dict:
    """Textes {conf, hosts, dhcp_hosts} (la configuration doit avoir passé `valider`).
    `utilisateur`/`groupe` : dnsmasq ouvre ses ports en root puis passe à ce compte, qui peut alors lire le dossier
    de travail et être signalé (SIGHUP) sans droits particuliers.
    `exclus` : noms de nœuds gardés sous leur propre nom mais retirés des noms de rôle (nœud tombé : plus de réponse A).""" 
    dom = cfg["domaine"].strip().lower()
    c = ["# Généré par Serena (cluster DNS/DHCP) — ne pas modifier à la main",
         f"pid-file={dossier}/dnsmasq.pid", f"log-facility={dossier}/dnsmasq.log",
         f"interface={cfg['interface'].strip()}", "bind-interfaces", "except-interface=lo",
         f"domain={dom}", f"local=/{dom}/", "expand-hosts", "domain-needed", "bogus-priv", "no-resolv", "no-hosts",
         f"addn-hosts={dossier}/hosts"]
    if utilisateur:
        c += [f"user={utilisateur}"] + ([f"group={groupe}"] if groupe else [])
    for a in _liste_ip(cfg.get("amont")):
        c.append(f"server={a}")
    if not cfg.get("dns_actif"):
        c.append("port=0")
    if cfg.get("dhcp_actif"):
        c += [f"dhcp-range={cfg['plage_debut'].strip()},{cfg['plage_fin'].strip()},{(cfg.get('bail') or '12h').strip().lower()}",
              f"dhcp-leasefile={dossier}/dnsmasq.leases", f"dhcp-hostsfile={dossier}/dhcp-hosts"]
        if (cfg.get("passerelle") or "").strip():
            c.append(f"dhcp-option=option:router,{cfg['passerelle'].strip()}")
        if cfg.get("dns_actif"):
            c.append("dhcp-option=option:domain-search," + dom)
        if cfg.get("autoritaire"):
            c.append("dhcp-authoritative")
        if cfg.get("pxe_actif"):      # démarrage réseau : TFTP + fichier de démarrage selon BIOS ou UEFI
            bios, efi = (cfg.get("pxe_bios") or "").strip(), (cfg.get("pxe_efi") or "").strip()
            c += ["enable-tftp", f"tftp-root={cfg['pxe_dossier'].strip()}"]
            if efi:
                c += ["dhcp-match=set:efi64,option:client-arch,7", "dhcp-match=set:efi64,option:client-arch,9", f"dhcp-boot=tag:efi64,{efi}"]
            if bios:
                c.append(f"dhcp-boot=tag:!efi64,{bios}" if efi else f"dhcp-boot={bios}")
    hosts = ["# noms DNS du cluster (généré)"]
    roles = {}
    dh = ["# adresses fixes (généré) : MAC,adresse,nom"]
    for n in sorted(noeuds, key=lambda x: _cle_ip(x.get("ip"))):
        nom, ip = n["nom"].strip().lower(), str(_ip(n["ip"]))
        hosts.append(f"{ip} {nom}.{dom} {nom}")
        if n.get("role", "autre") != "autre" and nom not in exclus:
            roles.setdefault(n["role"], []).append(ip)
        if (n.get("mac") or "").strip() and _ip(ip).version == 4:
            dh.append(f"{mac(n['mac'])},{ip},{nom}")
    for role in ROLES[:-1]:       # plusieurs lignes pour un même nom = plusieurs réponses A (répartition)
        hosts += [f"{ip} {role}.{dom}" for ip in roles.get(role, [])]
    return {"conf": "\n".join(c) + "\n", "hosts": "\n".join(hosts) + "\n", "dhcp_hosts": "\n".join(dh) + "\n"}


def _cle_ip(texte):
    ip = _ip(texte)
    return int(ip) if ip is not None else 0


def lire_baux(texte: str) -> list:
    """Baux de `dnsmasq.leases` (`échéance MAC adresse nom identifiant`) : [{mac, ip, nom, fin}], triés par adresse.
    fin = 0 : bail sans fin."""
    baux = []
    for ligne in (texte or "").splitlines():
        p = ligne.split()
        if len(p) >= 4 and _ip(p[2]) is not None and p[0].isdigit():
            baux.append({"mac": p[1].lower(), "ip": p[2], "nom": "" if p[3] == "*" else p[3], "fin": int(p[0])})
    return sorted(baux, key=lambda b: _cle_ip(b["ip"]))


def reglages_django(cfg: dict, noeuds: list, base: dict | None = None, reglages_roles: dict | None = None) -> dict:
    """Champs de l'éditeur de settings Django (clés de `DjangoSettingsEditorDialog._rows`) pour passer par les noms de
    rôle du cluster ; {} si aucun nœud `db-ecriture` ni `redis`. Le routeur et les caches sont générés par l'éditeur.
    `base` : configuration de Studio — nom, utilisateur et mot de passe de la base, port Redis (sinon l'éditeur garderait
    ses valeurs d'exemple une fois la synchronisation coupée). `reglages_roles` : réglages éditables des services (cluster_reglages) — lectures sur
    les réplicas (auto/oui/non), TLS et port de Redis tels que le nœud redis les écoute réellement."""
    from . import cluster_reglages as cg
    dom, roles, r = cfg["domaine"].strip().lower(), {n.get("role") for n in noeuds}, {}
    dj = cg.lire(reglages_roles, "django")
    if "db-ecriture" in roles:
        r.update(pg_sync=False, pg_host=f"db-ecriture.{dom}", pg_split=("db-lecture" in roles) if dj["pg_split"] == "auto" else dj["pg_split"] == "oui")
        if "db-lecture" in roles:
            r["pg_replica_hosts"] = f"db-lecture.{dom}"
        r.update({d: str(base[s]) for d, s in (("pg_name", "pg_db_name"), ("pg_user", "pg_db_user"), ("pg_password", "pg_db_password")) if (base or {}).get(s)})
    if "redis" in roles:
        rr = cg.lire(reglages_roles, "redis")
        tls = rr["port_clair"] == 0   # port clair fermé (défaut) : seul le TLS écoute
        r.update(redis_sync=False, redis_host=f"redis.{dom}", redis_tls=tls, redis_port=str(rr["tls_port"] if tls else rr["port_clair"]))
    return r


def inconnus(baux: list, noeuds: list) -> list:
    """Baux dont ni la MAC ni l'adresse ne sont celles d'un nœud saisi : machines à proposer à l'ajout."""
    macs = {mac(n.get("mac")) for n in noeuds} - {""}
    ips = {str(_ip(n.get("ip"))) for n in noeuds}
    return [b for b in baux if mac(b["mac"]) not in macs and b["ip"] not in ips]


def proposition(bail: dict, noeuds: list) -> dict:
    """Nœud proposé pour un bail inconnu : nom du bail (ou `noeud-<dernier octet>`), unique, rôle `autre`."""
    base = re.sub(r"[^a-z0-9-]", "-", (bail.get("nom") or "").lower()).strip("-")[:30]
    if not _RE_ETIQUETTE.match(base or "-"):
        base = "noeud-" + bail["ip"].rsplit(".", 1)[1]
    pris, nom, i = {(n.get("nom") or "").strip().lower() for n in noeuds}, base, 2
    while nom in pris:
        nom, i = f"{base}-{i}", i + 1
    return {"nom": nom, "ip": bail["ip"], "mac": mac(bail["mac"]), "role": "autre"}


def _port(ip: str, port: int, delai: float) -> bool:
    try:
        with socket.create_connection((ip, port), timeout=delai):
            return True
    except OSError:
        return False


def sonder(noeuds: list, delai: float = 1.0) -> list:
    """Santé par nœud : [{nom, role, ports: {port: ouvert}, ok}]. ok = un port du rôle répond ; None = rôle sans sonde."""
    def un(n):
        etat = {p: _port(str(_ip(n.get("ip"))), p, delai) for p in PORTS.get(n.get("role"), ())}
        return {"nom": n["nom"], "role": n.get("role", "autre"), "ports": etat, "ok": any(etat.values()) if etat else None}
    with ThreadPoolExecutor(max_workers=8) as ex:
        return list(ex.map(un, noeuds))


def a_retirer(noeuds: list, sante: list) -> list:
    """Noms des nœuds tombés à retirer des noms de rôle. Le dernier nœud d'un rôle reste : mieux vaut une adresse
    peut-être morte qu'un nom qui ne répond plus du tout."""
    tombe = {s["nom"] for s in sante if s["ok"] is False}
    garde = {n.get("role") for n in noeuds if n["nom"] not in tombe}
    return sorted(n["nom"] for n in noeuds if n["nom"] in tombe and n.get("role") in garde)
