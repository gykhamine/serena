# 12 — Attaques web courantes et défenses

> Objectif **défensif** : comprendre la faille pour mieux écrire du code sûr. À tester uniquement sur tes propres applications.

## La cause commune : mélanger données et instructions
La plupart des attaques viennent d'une entrée utilisateur traitée comme du **code**. Remède général : **séparer** les données des instructions, **valider** les entrées, **encoder** les sorties.

## 1. Injection SQL
Faille : construire une requête en collant du texte de l'utilisateur.
```python
import sqlite3
bd = sqlite3.connect(":memory:")
bd.execute("CREATE TABLE users (nom TEXT, mdp TEXT)")

# MAUVAIS : une saisie comme  ' OR '1'='1  change le sens de la requête
nom = "x' OR '1'='1"
requete = f"SELECT * FROM users WHERE nom = '{nom}'"

# BON : requête paramétrée, la donnée n'est jamais du SQL
bd.execute("SELECT * FROM users WHERE nom = ?", (nom,))
```
```js
// Node (pg, mysql2, better-sqlite3) : toujours des paramètres
db.prepare("SELECT * FROM users WHERE nom = ?").get(nom);
```
```cpp
// SQLite en C++ : sqlite3_prepare_v2 puis sqlite3_bind_text(stmt, 1, nom, -1, SQLITE_TRANSIENT);
```
Les ORM (Django, SQLAlchemy) paramètrent par défaut.

## 2. XSS (Cross-Site Scripting)
Faille : afficher une saisie dans une page sans l'**encoder** ; un `<script>` saisi par un utilisateur s'exécute chez les autres.
```python
import html
print(html.escape('<script>alert(1)</script>'))   # &lt;script&gt;alert(1)&lt;/script&gt;
```
```js
element.textContent = saisie;        // BON : texte, jamais interprété
// element.innerHTML = saisie;       // MAUVAIS avec une saisie non fiable
```
Défense supplémentaire — en-tête **CSP** :
```
Content-Security-Policy: default-src 'self'; script-src 'self'
```
Les moteurs de gabarits (Jinja2, Django) encodent automatiquement : ne pas désactiver l'échappement.

## 3. CSRF (Cross-Site Request Forgery)
Faille : un site tiers fait envoyer au navigateur de la victime (déjà connectée) une requête vers ton site. Défenses :
- **jeton CSRF** unique dans chaque formulaire ;
- cookies avec `SameSite=Lax` (ou `Strict`) ;
- ne jamais modifier de données avec un `GET`.

## 4. CORS (partage entre origines)
Le navigateur bloque par défaut les lectures entre origines différentes. Autoriser seulement ce qui est nécessaire :
```
Access-Control-Allow-Origin: https://mon-site.fr      # jamais * avec des cookies
```

## 5. Déni de service (DoS)
Saturer un service de requêtes. Défenses : **limite de débit** (rate limiting, code 429), timeouts, tailles maximales, mise en cache.
```python
import time
from collections import defaultdict
appels = defaultdict(list)
def autorise(ip, limite=10, fenetre=60):
    maintenant = time.time()
    appels[ip] = [t for t in appels[ip] if maintenant - t < fenetre]
    if len(appels[ip]) >= limite:
        return False
    appels[ip].append(maintenant)
    return True
```

## 6. Traversée de chemin (path traversal)
Faille : `../../etc/passwd` dans un nom de fichier demandé.
```python
from pathlib import Path
RACINE = Path("/var/www/fichiers").resolve()
def ouvrir(nom):
    chemin = (RACINE / nom).resolve()
    if not chemin.is_relative_to(RACINE):          # Python 3.9+
        raise PermissionError("chemin interdit")
    return chemin.read_bytes()
```

## 7. Dépassement de tampon (C/C++)
Faille : écrire au-delà d'un tableau.
```cpp
char nom[8];
// strcpy(nom, saisie);                           // MAUVAIS : aucune limite
snprintf(nom, sizeof nom, "%s", saisie);          // BON : taille bornée
std::string s = saisie;                           // MIEUX : std::string gère la taille
```
Python et JavaScript ne souffrent pas de cette faille (mémoire gérée).

## 8. Injection de commandes
```python
import subprocess
# MAUVAIS : os.system("ping " + hote)   → hote = "x; rm -rf ~"
subprocess.run(["ping", "-c", "1", hote], check=True, timeout=5)   # BON : liste d'arguments, sans shell
```

## Liste de référence
L'**OWASP Top 10** recense les risques web les plus fréquents : à consulter régulièrement.

## Pièges à retenir
- Valider **côté serveur** : la validation en JavaScript côté navigateur est contournable.
- Encoder à la **sortie** selon le contexte (HTML, URL, SQL, shell).
- Ne pas afficher les erreurs internes (traces, requêtes SQL) à l'utilisateur.
- Mettre à jour les dépendances : beaucoup d'attaques exploitent des failles connues.

## Exercices
1. Rends la fonction de connexion d'un petit script sûre contre l'injection SQL.
2. Affiche un commentaire utilisateur sans XSS en JavaScript, puis en Python.
3. Écris une fonction de service de fichiers qui bloque `../`.
