"""cluster_reglages.py — réglages ÉDITABLES des services du cluster (module pur, sans GTK).

Avant, chaque valeur de configuration (port, dossier d'export NFS, options de montage, réplication PostgreSQL, TLS de Redis…) était écrite en dur
dans cluster_roles.py. Elles sont désormais déclarées ici, une seule fois, avec leur valeur par défaut, leur type et leur contrôle ; l'interface
(onglet « Services » du cluster) est construite à partir de ce schéma, cluster_roles.plan_role en lit les valeurs, et cluster_reseau.reglages_django
y prend les choix côté application Django. Le réseau (DNS/DHCP) a déjà ses propres réglages (onglet « Réglages »).

Sections : web, nfs, redis, postgres (partagée par db-ecriture et db-lecture : un réplica doit suivre le même dossier de données, le même
utilisateur de réplication et les mêmes ports que l'écrivain), django.
Les valeurs finissent dans des scripts shell ou du SQL exécutés en root sur les nœuds : chaque type est donc validé strictement (jamais de
guillemet, d'espace ni de `;`), et rien d'invalide n'est accepté en silence : `valider` rend la liste des erreurs, `lire` ne rend que des valeurs
saines (défaut à la place d'une valeur absente).
Réglages enregistrés dans la config : « cluster_reglages_roles » = {section: {clé: valeur}}."""
from __future__ import annotations

import re

P = "cluster_reglages.py:"

# (clé, type, défaut, contrainte) — types : chemin, options, ports, entier (contrainte = (min, max)), mode, ident, texte_pg, bool, choix (contrainte = valeurs)
SCHEMA = {
    "web": [
        ("pare_feu", "bool", True, None),
        ("ports", "ports", "80,443", None),
        ("montage", "chemin", "/srv/media", None),
        ("options_montage", "options", "defaults,_netdev,nofail", None),
    ],
    "nfs": [
        ("pare_feu", "bool", True, None),
        ("ports", "ports", "2049", None),
        ("dossier", "chemin", "/srv/nfs/media", None),
        ("mode", "mode", "775", None),
        ("options", "options", "rw,sync,no_subtree_check,root_squash", None),
    ],
    "redis": [
        ("pare_feu", "bool", True, None),
        ("tls_port", "entier", 6379, (1, 65535)),
        ("port_clair", "entier", 0, (0, 65535)),   # 0 = port sans TLS fermé (seul le TLS écoute) ; Django suit (TLS si 0)
        ("jours_certificat", "entier", 3650, (1, 36500)),
        ("protected_mode", "bool", False, None),
        ("clients_tls", "bool", False, None),
    ],
    "postgres": [
        ("pare_feu", "bool", True, None),
        ("ports", "ports", "5432", None),
        ("dossier_donnees", "chemin", "/var/lib/pgsql/data", None),
        ("utilisateur_repl", "ident", "gy_repl", None),
        ("methode_auth", "choix", "scram-sha-256", ("scram-sha-256", "md5")),
        ("listen_addresses", "texte_pg", "*", None),
        ("wal_level", "choix", "replica", ("replica", "logical")),
        ("max_wal_senders", "entier", 10, (1, 1000)),
        ("hot_standby", "bool", True, None),
        ("wal_keep_size", "texte_pg", "512MB", None),
    ],
    "django": [
        ("pg_split", "choix", "auto", ("auto", "oui", "non")),   # lectures sur les réplicas : auto = dès qu'un nœud db-lecture existe
    ],
}
SECTIONS = tuple(SCHEMA)
SECTION_DU_ROLE = {"web": "web", "nfs": "nfs", "redis": "redis", "db-ecriture": "postgres", "db-lecture": "postgres"}

_RE = {
    "chemin": re.compile(r"^/[A-Za-z0-9._/-]*[A-Za-z0-9._-]$"),
    "options": re.compile(r"^[A-Za-z0-9_,=.:-]+$"),
    "mode": re.compile(r"^[0-7]{3,4}$"),
    "ident": re.compile(r"^[a-z_][a-z0-9_]{0,30}$"),
    "texte_pg": re.compile(r"^[A-Za-z0-9_.*,:-]+$"),
}


def _specs(section):
    return {c: (typ, defaut, contr) for c, typ, defaut, contr in SCHEMA[section]}


def defauts(section: str) -> dict:
    return {c: d for c, _t, d, _x in SCHEMA[section]}


def normaliser(typ, valeur, contrainte=None):
    """Valeur saine (du bon type) ou ValueError."""
    if typ == "bool":
        if isinstance(valeur, bool):
            return valeur
        raise ValueError(valeur)
    if typ == "entier":
        try:
            n = int(str(valeur).strip())
        except ValueError:
            raise ValueError(valeur) from None
        if contrainte and not contrainte[0] <= n <= contrainte[1]:
            raise ValueError(valeur)
        return n
    s = str(valeur).strip()
    if typ == "choix":
        if s in contrainte:
            return s
        raise ValueError(valeur)
    if typ == "ports":
        parts = [p.strip() for p in s.split(",") if p.strip()]
        if not parts or not all(p.isdigit() and 1 <= int(p) <= 65535 for p in parts):
            raise ValueError(valeur)
        return ",".join(str(int(p)) for p in parts)
    if typ == "chemin" and ".." in s.split("/"):
        raise ValueError(valeur)
    if typ in _RE and _RE[typ].match(s):
        return s
    raise ValueError(valeur)


def valider(enregistres: dict | None) -> list:
    """Erreurs sous forme (clé i18n, arguments) ; liste vide si tout est valide. Clés ou sections inconnues : ignorées (anciennes versions)."""
    err = []
    for section, vals in (enregistres or {}).items():
        if section not in SCHEMA or not isinstance(vals, dict):
            continue
        specs = _specs(section)
        for cle, valeur in vals.items():
            if cle not in specs:
                continue
            typ, _d, contr = specs[cle]
            try:
                normaliser(typ, valeur, contr)
            except ValueError:
                err.append((P + "invalide", (f"{section}.{cle}", str(valeur))))
    return err


def lire(enregistres: dict | None, section: str) -> dict:
    """Réglages complets d'une section : enregistrés si valides, sinon défaut."""
    sortie = defauts(section)
    saisis = (enregistres or {}).get(section) or {}
    for cle, (typ, _d, contr) in _specs(section).items():
        if cle in saisis:
            try:
                sortie[cle] = normaliser(typ, saisis[cle], contr)
            except ValueError:
                pass
    return sortie


def ports(r: dict) -> list:
    """Ports du pare-feu d'une section : « ports » (liste) ou « tls_port » (Redis)."""
    if "ports" in r:
        return [int(p) for p in str(r["ports"]).split(",")]
    return [int(r["tls_port"])] + ([int(r["port_clair"])] if r.get("port_clair") else [])   # Redis
