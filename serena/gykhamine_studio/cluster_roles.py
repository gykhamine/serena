"""cluster_roles.py — installer et configurer un nœud selon son rôle (Fedora : dnf, systemd, firewalld), par SSH.

Tout est pur : `plan_role` rend la liste d'étapes {titre, cmd, entree} ; `appliquer` les joue avec un exécuteur fourni
(`cluster_ssh.executer` en vrai, une fonction factice dans les tests) et s'arrête à la première qui échoue.
* Les mots de passe ne passent jamais dans une ligne de commande : ils voyagent par l'entrée standard (`entree`).
* Rejouable : chaque étape vérifie avant d'agir (paquet déjà là, rôle SQL déjà créé, ligne pg_hba déjà ajoutée).
* Un réplica ne touche jamais à un dossier de données non vide : il s'arrête avec une erreur.
* Le pare-feu n'ouvre les ports du rôle qu'au sous-réseau du cluster.
Titres et erreurs sont des clés i18n (clé, arguments), comme `cluster_reseau.valider`."""
from __future__ import annotations

import ipaddress
import re
import secrets as _s

_P = "cluster_roles.py:"
_RE_ID = re.compile(r"^[a-z_][a-z0-9_]{0,30}$")
PG_DATA = "/var/lib/pgsql/data"
PORTS = {"web": (80, 443), "db-ecriture": (5432,), "db-lecture": (5432,), "redis": (6379,), "nfs": (2049,)}
_PSQL = ["runuser", "-u", "postgres", "--", "psql", "-v", "ON_ERROR_STOP=1", "-q"]


def secrets(existants: dict | None) -> dict:
    """Secrets du cluster, créés une fois (mot de passe de réplication) puis conservés."""
    s = dict(existants or {})
    s.setdefault("pg_repl", _s.token_urlsafe(24))
    return s


def _sh(titre, script, entree=None):
    return {"titre": titre, "cmd": ["sh", "-c", script], "entree": entree}


def _paquets(*noms):
    return {"titre": (_P + "e_paquets", (" ".join(noms),)), "cmd": ["dnf", "install", "-y", *noms], "entree": None}


def _service(nom, redemarrer=False):
    return _sh((_P + "e_service", (nom,)), f"systemctl enable --now {nom}" + (f" && systemctl restart {nom}" if redemarrer else ""))


def _pare_feu(reseau, ports):
    regles = " ".join(f'firewall-cmd -q --permanent --add-rich-rule="rule family=ipv{ipaddress.ip_network(reseau).version} source address={reseau} port port={p} protocol=tcp accept";'
                      for p in ports)
    return _sh((_P + "e_pare_feu", (", ".join(map(str, ports)),)),
               f"if command -v firewall-cmd >/dev/null && systemctl is-active -q firewalld; then {regles} firewall-cmd -q --reload; fi")


def _sql_roles(db, user, mdp, repl):
    q = lambda x: x.replace("'", "''")
    def role(nom, mot, option):
        return (f"IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='{nom}') THEN CREATE ROLE {nom} {option} LOGIN PASSWORD '{q(mot)}'; "
                f"ELSE ALTER ROLE {nom} PASSWORD '{q(mot)}'; END IF;")
    return (f"DO $gy$ BEGIN {role(user, mdp, '')} {role('gy_repl', repl, 'REPLICATION')} END $gy$;\n"
            f"SELECT 'CREATE DATABASE {db} OWNER {user}' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='{db}')\\gexec\n")


def plan_role(noeud: dict, noeuds: list, reseau: str, secrets_: dict, base: dict) -> tuple:
    """(étapes, erreurs) pour installer le rôle de `noeud`. `reseau` : sous-réseau du cluster ; `base` : pg_db_name,
    pg_db_user, pg_db_password de Studio (la base de l'application)."""
    role, ip, err = noeud.get("role"), noeud.get("ip"), []
    if role not in PORTS:
        return [], [(_P + "pas_de_role", (role,))]
    try:
        reseau = str(ipaddress.ip_network(reseau, strict=False))
    except ValueError:
        return [], [(_P + "reseau", (reseau,))]
    pare = _pare_feu(reseau, PORTS[role])
    if role == "web":
        nfs = next((n for n in noeuds if n.get("role") == "nfs"), None)
        montage = [_sh((_P + "e_montage_nfs", (nfs["ip"],)), f"mkdir -p /srv/media; grep -q gykhamine-nfs /etc/fstab || echo '{nfs['ip']}:/srv/nfs/media /srv/media nfs defaults,_netdev,nofail 0 0 # gykhamine-nfs' >> /etc/fstab; mount /srv/media")] if nfs else []
        return [_paquets("nginx", *(["nfs-utils"] if nfs else [])), _service("nginx"), *montage, pare], []
    if role == "nfs":
        export = _sh((_P + "e_export_nfs", (reseau,)), f"mkdir -p /srv/nfs/media /etc/exports.d; chmod 775 /srv/nfs/media; echo '/srv/nfs/media {reseau}(rw,sync,no_subtree_check,root_squash)' > /etc/exports.d/gykhamine.exports")
        return [_paquets("nfs-utils"), export, _service("nfs-server", True), pare], []
    if role == "redis":
        conf = _sh((_P + "e_conf_redis", ()), f"d=/etc/redis; test -f $d/tls.key || openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj /CN={ip} -keyout $d/tls.key -out $d/tls.crt 2>/dev/null; chown redis: $d/tls.key $d/tls.crt; chmod 600 $d/tls.key; "
                                                      f"sed -i -e 's/^bind .*/bind 127.0.0.1 {ip}/' -e 's/^protected-mode .*/protected-mode no/' -e 's/^port .*/port 0/' /etc/redis/redis.conf; grep -q gykhamine-tls /etc/redis/redis.conf || printf '%s\\n' '# gykhamine-tls' 'tls-port 6379' 'tls-cert-file /etc/redis/tls.crt' 'tls-key-file /etc/redis/tls.key' 'tls-ca-cert-file /etc/redis/tls.crt' 'tls-auth-clients no' >> /etc/redis/redis.conf")
        return [_paquets("redis"), conf, _service("redis", True), pare], []
    db, user, mdp = (base.get("pg_db_name") or ""), (base.get("pg_db_user") or ""), (base.get("pg_db_password") or "")
    if not (db and user and mdp):
        return [], [(_P + "pas_de_base", ())]
    if not (_RE_ID.match(db) and _RE_ID.match(user)):
        return [], [(_P + "nom_base", (f"{db} / {user}",))]
    if "$gy$" in mdp or "\n" in mdp or "\0" in mdp:
        return [], [(_P + "mdp_base", ())]
    paquets = _paquets("postgresql-server", "postgresql-contrib")
    if role == "db-ecriture":
        reglages = "\n".join(f"ALTER SYSTEM SET {k};" for k in ("listen_addresses='*'", "wal_level='replica'", "max_wal_senders=10",
                                                               "hot_standby=on", "wal_keep_size='512MB'")) + "\n"
        hba = _sh((_P + "e_hba", (reseau,)), f"f={PG_DATA}/pg_hba.conf; grep -q gykhamine-cluster $f || printf '%s\\n' '# gykhamine-cluster' "
                  f"'host all {user} {reseau} scram-sha-256' 'host replication gy_repl {reseau} scram-sha-256' >> $f")
        return [paquets, _sh((_P + "e_initdb", ()), f"test -f {PG_DATA}/PG_VERSION || postgresql-setup --initdb"), _service("postgresql"),
                {"titre": (_P + "e_reglages_pg", ()), "cmd": [*_PSQL], "entree": reglages}, hba, _service("postgresql", True),
                {"titre": (_P + "e_roles_pg", (db, user)), "cmd": [*_PSQL], "entree": _sql_roles(db, user, mdp, secrets_["pg_repl"])}, pare], []
    primaire = next((n for n in noeuds if n.get("role") == "db-ecriture"), None)
    if not primaire:
        return [], [(_P + "pas_de_primaire", ())]
    copie = (f"read -r PGPASSWORD; export PGPASSWORD; D={PG_DATA}; if [ -f $D/standby.signal ]; then exit 0; fi; "
             f"if [ -n \"$(ls -A $D 2>/dev/null)\" ]; then echo 'data directory not empty' >&2; exit 3; fi; "
             f"runuser -u postgres -- pg_basebackup -h {primaire['ip']} -U gy_repl -D $D -R -X stream")
    return [paquets, _sh((_P + "e_basebackup", (primaire["ip"],)), copie, secrets_["pg_repl"] + "\n"), _service("postgresql"), pare], []


def appliquer(etapes: list, executeur, journal, sudo: bool = False) -> bool:
    """Joue les étapes dans l'ordre ; `executeur(cmd, entree)` -> (code, sortie) ; `journal(étape, code, sortie)`.
    Vrai si tout a réussi (arrêt à la première étape en échec)."""
    for e in etapes:
        code, sortie = executeur((["sudo", "-n"] if sudo else []) + e["cmd"], e["entree"])
        journal(e, code, sortie)
        if code:
            return False
    return True


def _requete(sql):
    return ["runuser", "-u", "postgres", "--", "psql", "-tA", "-c", sql]


def sonde_replication(noeuds: list, executeur) -> list:
    """Réplication vue par PostgreSQL : [{nom, role, ok, detail}]. `executeur(noeud, cmd)` -> (code, sortie).
    db-ecriture : au moins autant de réplicas connectés que de nœuds db-lecture ; db-lecture : en mode réplica (recovery)."""
    attendus = sum(1 for n in noeuds if n.get("role") == "db-lecture")
    res = []
    for n in noeuds:
        if n.get("role") == "db-ecriture":
            code, s = executeur(n, _requete("select count(*) from pg_stat_replication"))
            ok = code == 0 and s.strip().isdigit() and int(s) >= attendus
        elif n.get("role") == "db-lecture":
            code, s = executeur(n, _requete("select pg_is_in_recovery()"))
            ok = code == 0 and s.strip() == "t"
        else:
            continue
        res.append({"nom": n["nom"], "role": n["role"], "ok": ok, "detail": s.strip()[-80:]})
    return res


def etape_promotion() -> dict:
    return {"titre": (_P + "e_promouvoir", ()), "cmd": _requete("select pg_promote(true, 60)"), "entree": None}


def apres_promotion(noeuds: list, nom: str) -> list:
    """Rôles après promotion de `nom` : il devient db-ecriture, l'ancien écrivain passe à « autre » (hors noms de rôle).
    Les autres réplicas suivaient l'ancien écrivain : ils sont à reconstruire (non fait ici)."""
    return [{**n, "role": "db-ecriture" if n["nom"] == nom else "autre" if n.get("role") == "db-ecriture" else n.get("role", "autre")}
            for n in noeuds]


def etape_rattacher(ip_ecrivain: str, mdp_repl: str) -> dict:
    """Rattache un ancien écrivain comme réplica du nouvel écrivain `ip_ecrivain` : ses données sont déplacées dans `.ancien-<date>`, pas effacées."""
    ipaddress.ip_address(ip_ecrivain)
    script = (f"read -r PGPASSWORD; export PGPASSWORD; D={PG_DATA}; systemctl stop postgresql; "
              f"if [ -d $D ]; then mv $D $D.ancien-$(date +%s) || exit 3; fi; mkdir -m 700 $D && chown postgres: $D && "
              f"runuser -u postgres -- pg_basebackup -h {ip_ecrivain} -U gy_repl -D $D -R -X stream && systemctl start postgresql")
    return _sh((_P + "e_basebackup", (ip_ecrivain,)), script, mdp_repl + "\n")
