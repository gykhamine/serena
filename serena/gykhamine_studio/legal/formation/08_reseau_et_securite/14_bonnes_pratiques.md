# 14 — Bonnes pratiques : pare-feu, journaux et robustesse

## Le pare-feu (firewall)
Il filtre le trafic selon des règles (adresse, port, protocole). Politique saine : **tout interdire, autoriser seulement le nécessaire**.
```bash
# Linux avec ufw (exemple)
sudo ufw default deny incoming
sudo ufw allow 22/tcp          # SSH
sudo ufw allow 443/tcp         # HTTPS
sudo ufw enable
sudo ufw status
```
Autres éléments : **proxy inverse** (Nginx) devant l'application, **VPN** pour l'accès distant, **segmentation** du réseau (base de données non exposée à Internet).

## Voir ce qui écoute sur ta machine
```bash
ss -tlnp            # ports TCP à l'écoute et programmes associés (Linux)
```
```python
import socket
def verifier_ports_locaux(ports):
    for p in ports:
        with socket.socket() as s:
            s.settimeout(0.3)
            etat = "OUVERT" if s.connect_ex(("127.0.0.1", p)) == 0 else "fermé"
            print(p, etat)
verifier_ports_locaux([22, 80, 443, 5432, 8000])
```
Un service qui n'a pas besoin d'être joignable de l'extérieur doit écouter sur `127.0.0.1` seulement.

## Validation stricte des entrées
```python
import re
MOTIF_NOM = re.compile(r"[A-Za-z0-9_]{3,20}")

def valider_nom(nom: str) -> str:
    if not isinstance(nom, str) or not MOTIF_NOM.fullmatch(nom):
        raise ValueError("nom invalide")
    return nom
```
```js
const valider = n => typeof n === "string" && /^[A-Za-z0-9_]{3,20}$/.test(n);
```
```cpp
#include <regex>
bool valider(const string& n) { return regex_match(n, regex("[A-Za-z0-9_]{3,20}")); }
```
Principe : **liste blanche** (ce qui est permis), taille **bornée**, type vérifié.

## Journalisation (logs)
Journaliser les événements de sécurité : connexions réussies/échouées, refus d'accès, erreurs serveur.
```python
import logging
logging.basicConfig(filename="securite.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
logging.warning("Échec de connexion pour %s depuis %s", "isac", "203.0.113.7")
```
Règles : **ne jamais** journaliser mots de passe, jetons ou numéros de carte ; protéger les journaux ; les surveiller.

## Gestion des secrets
```python
import os
cle_api = os.environ["CLE_API"]       # lue depuis l'environnement, jamais écrite dans le code
```
```js
const cleApi = process.env.CLE_API;
```
Ne jamais envoyer de secret dans un dépôt Git ; utiliser un fichier `.env` **ignoré** par Git (`.gitignore`) ou un coffre de secrets.

## Dépendances et mises à jour
```bash
pip list --outdated        pip install pip-audit && pip-audit      # vulnérabilités connues
npm audit                  # idem pour Node
```
Mettre à jour régulièrement le système et les bibliothèques.

## Sauvegardes
Règle **3-2-1** : 3 copies, sur 2 supports différents, dont 1 hors site. Tester la **restauration**. Une sauvegarde jamais restaurée n'est pas une sauvegarde.

## En-têtes de sécurité web (récapitulatif)
```
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
```

## Liste de contrôle avant mise en production
- [ ] HTTPS partout, certificat valide
- [ ] Mode `DEBUG` désactivé
- [ ] Secrets hors du code
- [ ] Requêtes SQL paramétrées, sorties encodées
- [ ] Limites de débit, de taille, timeouts
- [ ] Mots de passe hachés (scrypt/Argon2), 2FA proposée
- [ ] Journaux actifs, sauvegardes testées
- [ ] Dépendances à jour, ports inutiles fermés

## Pièges à retenir
- Une seule couche de protection ne suffit jamais (défense en profondeur).
- La sécurité se **teste** : relire le code, auditer les dépendances, simuler des entrées hostiles sur son propre système.
- En cas d'incident : isoler, comprendre, corriger, changer les secrets, informer si des données personnelles sont touchées.

## Exercices
1. Liste les ports ouverts sur ta machine avec `ss -tlnp` et justifie chacun.
2. Ajoute la journalisation des échecs de connexion à un petit serveur.
3. Passe la liste de contrôle sur un de tes projets et note ce qui manque.
