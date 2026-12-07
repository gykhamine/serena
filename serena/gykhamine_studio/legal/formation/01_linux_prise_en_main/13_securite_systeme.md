# 13 — La sécurité du système Linux

## Les principes
1. **Moindre privilège** : chaque utilisateur et chaque service n'a que les droits nécessaires.
2. **Surface d'attaque minimale** : pas de service ni de port inutile.
3. **Défense en profondeur** : droits des fichiers + pare-feu + authentification forte + journaux + mises à jour.
4. **Tout peut être compromis** : prévoir la détection (journaux) et la reprise (sauvegardes).

## 1. Comptes et accès
```bash
sudo -l                              # mes droits sudo
awk -F: '$3 == 0 {print $1}' /etc/passwd     # comptes d'UID 0 : seul « root » doit apparaître
awk -F: '($2 == "" ) {print $1}' /etc/shadow # comptes sans mot de passe (droits admin requis) : doit être vide
last -n 10                           # dernières connexions
lastb -n 10                          # dernières tentatives ÉCHOUÉES (droits admin)
sudo passwd -l compte                # verrouiller un compte
```
Règles : pas de connexion directe en root, un compte par personne, mots de passe longs, comptes inutilisés supprimés ou verrouillés.

## 2. SSH : l'accès distant sûr
Préférer les **clés** aux mots de passe.
```bash
ssh-keygen -t ed25519                       # créer une paire de clés (~/.ssh/id_ed25519*)
ssh-copy-id utilisateur@serveur             # déposer la clé publique sur le serveur
chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys ~/.ssh/id_ed25519
```
La **clé privée** ne quitte jamais ta machine et se protège par une phrase de passe.

Configuration du serveur, fichier `/etc/ssh/sshd_config` :
```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
AllowUsers isac alice
```
```bash
sudo sshd -t                           # tester la syntaxe AVANT de recharger
sudo systemctl reload sshd             # (le nom du service peut varier : sshd ou ssh)
```
**Garder une session ouverte** pendant le test : une erreur de configuration peut verrouiller l'accès.

## 3. Pare-feu et ports
```bash
ss -tlnp                                # qui écoute, sur quel port, quel programme
sudo ss -tulnp | grep -v 127.0.0.1      # ce qui est joignable de l'extérieur
```
Tout service qui n'a pas besoin d'être joignable doit écouter sur `127.0.0.1` seulement. Un pare-feu applique la politique « tout interdire sauf le nécessaire ». Sur les systèmes qui utilisent **firewalld** (vérifier : `systemctl is-active firewalld`) :
```bash
sudo firewall-cmd --state
sudo firewall-cmd --list-all
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```
`--permanent` écrit la règle pour le futur, `--reload` l'applique.

## 4. Mises à jour de sécurité
```bash
sudo dnf check-update                   # quelles mises à jour existent
sudo dnf upgrade                        # appliquer les mises à jour
sudo dnf upgrade --security             # seulement les correctifs de sécurité (si le dépôt les signale)
```
Appliquer les mises à jour régulièrement est **la mesure de sécurité la plus rentable** : la plupart des attaques utilisent des failles déjà corrigées. Après la mise à jour du noyau ou de bibliothèques centrales, un redémarrage peut être nécessaire.

## 5. Contrôle d'accès obligatoire : SELinux
Certaines distributions de cette famille offrent **SELinux** : un second niveau de contrôle, **en plus** des droits classiques. Même si un service est compromis, il ne peut toucher que ce que sa politique lui autorise.
```bash
getenforce                              # Enforcing / Permissive / Disabled
ls -Z fichier                           # contexte de sécurité d'un fichier
ps -eZ | grep nom                       # contexte d'un processus
sudo ausearch -m avc -ts recent         # refus récents (journal d'audit)
```
Ne pas le **désactiver** pour « régler » une erreur : lire le refus, puis corriger le contexte ou la règle. `Permissive` journalise sans bloquer, utile pour diagnostiquer.

## 6. Journaux : détecter
```bash
journalctl -p err -b                         # erreurs depuis le démarrage
journalctl -u sshd --since today | grep -i "failed"   # échecs de connexion SSH
sudo ausearch -m USER_LOGIN -ts today        # audit des connexions (si auditd actif)
```
Les journaux d'authentification sont aussi dans `/var/log/` (nom du fichier selon la distribution). Les **protéger** (lecture réservée) et les **sauvegarder** hors de la machine.

## 7. Fichiers sensibles à auditer
```bash
find / -xdev -perm -4000 -type f 2>/dev/null          # programmes setuid
find / -xdev -type f -perm -0002 2>/dev/null          # fichiers modifiables par TOUS
find / -xdev -type d -perm -0002 ! -perm -1000 2>/dev/null   # dossiers publics SANS sticky bit
ls -l /etc/shadow /etc/passwd /etc/ssh/sshd_config
```

## Python — un mini-audit
```python
import os, stat
from pathlib import Path

def audit(racine="/etc"):
    for p in Path(racine).rglob("*"):
        try:
            st = p.lstat()
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode) and st.st_mode & stat.S_IWOTH:
            print("modifiable par tous :", p)
        if stat.S_ISREG(st.st_mode) and st.st_mode & stat.S_ISUID:
            print("setuid :", p)

audit()
attendu = {"/etc/shadow": 0o000, "/etc/ssh/sshd_config": 0o600}
for chemin, droits in attendu.items():
    if os.path.exists(chemin):
        print(chemin, oct(os.stat(chemin).st_mode & 0o777), "attendu :", oct(droits))
```

## JavaScript (Node)
```js
const fs = require("fs"), path = require("path");
function audit(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    try {
      const st = fs.lstatSync(p);
      if (st.isFile() && (st.mode & 0o002)) console.log("modifiable par tous :", p);
      if (st.isDirectory() && !st.isSymbolicLink()) audit(p);
    } catch { /* accès refusé : ignorer */ }
  }
}
audit("/etc");
```

## C++
```cpp
#include <filesystem>
#include <sys/stat.h>
namespace fs = std::filesystem;
error_code ec;
for (auto it = fs::recursive_directory_iterator("/etc", fs::directory_options::skip_permission_denied, ec);
     it != fs::recursive_directory_iterator(); it.increment(ec)) {
    struct stat st;
    if (lstat(it->path().c_str(), &st) == 0 && S_ISREG(st.st_mode) && (st.st_mode & S_IWOTH))
        cout << "modifiable par tous : " << it->path() << endl;
}
```

## Liste de contrôle du système
- [ ] Mises à jour appliquées régulièrement
- [ ] Pas de connexion SSH en root, clés plutôt que mots de passe
- [ ] Seuls les ports nécessaires sont ouverts (`ss -tlnp`)
- [ ] Pare-feu actif avec politique restrictive
- [ ] Chaque service tourne sous son propre compte, sans privilèges inutiles
- [ ] SELinux (ou équivalent) laissé actif quand la distribution le fournit
- [ ] Journaux consultés, protégés, sauvegardés
- [ ] Aucun fichier sensible modifiable par tous
- [ ] Sauvegardes testées (restauration réellement essayée)

## Pièges à retenir
- Ne jamais désactiver un mécanisme de sécurité « pour tester » sans le réactiver.
- Modifier la configuration SSH ou le pare-feu à distance : **garder une session ouverte** pour pouvoir revenir en arrière.
- Un script d'audit ne remplace pas la lecture des journaux.
- N'exécuter ces audits que sur **tes propres machines**.

## Exercices
1. Liste les ports en écoute sur ta machine et justifie chacun.
2. Vérifie qu'un seul compte a l'UID 0.
3. Cherche les fichiers modifiables par tous dans ton dossier personnel et corrige-les.
