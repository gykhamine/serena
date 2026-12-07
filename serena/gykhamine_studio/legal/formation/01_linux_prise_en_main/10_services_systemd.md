# 10 — Les services et systemd

## Définition
Un **service** (ou démon) est un programme qui tourne en arrière-plan : serveur web, base de données, tâche de surveillance. Sur les distributions de la famille DNF, le gestionnaire de services est **systemd** : c'est le processus de **PID 1**. Il démarre les services au boot, les surveille, les redémarre en cas de panne et collecte leurs journaux.

Les éléments qu'il gère s'appellent des **unités** (fichiers `.service`, `.timer`, `.socket`, `.target`…).

## Bash (référence) — piloter un service
```bash
systemctl status nom.service          # état, PID, derniers messages
sudo systemctl start nom.service      # démarrer maintenant
sudo systemctl stop nom.service       # arrêter (envoie SIGTERM)
sudo systemctl restart nom.service    # arrêter puis démarrer
sudo systemctl reload nom.service     # recharger la configuration (si prévu)
sudo systemctl enable nom.service     # démarrer automatiquement au boot
sudo systemctl disable nom.service
sudo systemctl enable --now nom.service   # enable + start
systemctl is-active nom.service       # active / inactive / failed
systemctl list-units --type=service --state=running
systemctl --failed                    # services en échec
```
`start/stop` agissent **maintenant** ; `enable/disable` agissent au **prochain démarrage**.

## Lire les journaux : `journalctl`
```bash
journalctl -u nom.service             # journal d'un service
journalctl -u nom.service -f          # suivre en direct
journalctl -u nom.service --since "1 hour ago"
journalctl -p err -b                  # erreurs depuis le dernier démarrage
journalctl -n 50 --no-pager           # 50 dernières lignes
```

## Écrire sa propre unité
Fichier `/etc/systemd/system/monapp.service` :
```ini
[Unit]
Description=Mon application Python
After=network.target

[Service]
Type=simple
User=monapp
Group=monapp
WorkingDirectory=/opt/monapp
ExecStart=/usr/bin/python3 /opt/monapp/app.py
Restart=on-failure
RestartSec=5
Environment=MODE=production
EnvironmentFile=/etc/monapp.env

# Durcissement (sécurité)
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/monapp

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload          # relire les unités après modification
sudo systemctl enable --now monapp.service
systemctl status monapp.service
```
Les options de la section « Durcissement » appliquent le **moindre privilège** : le service ne voit ni le dossier personnel des utilisateurs ni le reste du système.

## Minuteries : `timer` (alternative à cron)
`/etc/systemd/system/sauvegarde.timer` :
```ini
[Unit]
Description=Sauvegarde quotidienne

[Timer]
OnCalendar=*-*-* 02:00:00
Persistent=true

[Install]
WantedBy=timers.target
```
Associé à un `sauvegarde.service` de type `oneshot`. `systemctl list-timers` liste les minuteries.

## Python — un programme adapté à systemd
```python
import signal, sys, time, logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")   # stdout → journalctl
arret = False
def stop(*_):
    global arret; arret = True
signal.signal(signal.SIGTERM, stop)       # systemctl stop envoie SIGTERM

logging.info("service démarré")
while not arret:
    # travail périodique
    time.sleep(1)
logging.info("arrêt propre")
sys.exit(0)
```
Ce qui sort sur stdout/stderr est **automatiquement** capturé par `journalctl` : pas besoin de gérer des fichiers de journal soi-même.

## JavaScript (Node)
```js
console.log("service démarré");                 // → journalctl
const t = setInterval(() => { /* travail */ }, 1000);
process.on("SIGTERM", () => { clearInterval(t); console.log("arrêt propre"); process.exit(0); });
```

## C++
```cpp
volatile sig_atomic_t arret = 0;
void gerer(int) { arret = 1; }
int main() {
    signal(SIGTERM, gerer);
    cout << "service démarré" << endl;          // vidé vers le journal
    while (!arret) sleep(1);
    cout << "arrêt propre" << endl;
}
```
Avec `Type=simple`, le programme reste au **premier plan** : ne pas le « démoniser » soi-même (pas de double `fork`), systemd s'en charge.

## Pièges à retenir
- Après toute modification d'un fichier d'unité : `systemctl daemon-reload`.
- Un service qui plante en boucle peut être limité par systemd : voir `systemctl status` et `journalctl`.
- Donner un `User=` non privilégié à chaque service.
- Le chemin de `ExecStart` doit être **absolu**.
- Les variables d'environnement de ta session ne sont **pas** celles du service : les déclarer avec `Environment=` ou `EnvironmentFile=`.
- Protéger le `EnvironmentFile` (droits `600`) s'il contient des secrets.

## Exercices
1. Écris une unité qui lance un petit script Python et le redémarre en cas de panne ; teste en le tuant avec `kill`.
2. Retrouve avec `journalctl` les messages d'un service des 10 dernières minutes.
3. Ajoute `ProtectHome=true` et `PrivateTmp=true` à ton unité et vérifie qu'elle fonctionne encore.
