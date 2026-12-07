# 08 — Les principes de la sécurité

## Définition
La **sécurité informatique** protège un système contre les usages non voulus. Trois objectifs, la **triade CIA** :

| Objectif | Question | Exemple d'atteinte |
|---|---|---|
| **Confidentialité** | Qui peut lire ? | fuite de mots de passe |
| **Intégrité** | Qui peut modifier ? | virement dont le montant est altéré |
| **Disponibilité** | Le service répond-il ? | site saturé (déni de service) |

On ajoute souvent l'**authenticité** (qui est vraiment l'interlocuteur ?) et la **non-répudiation** (impossible de nier une action).

## Vocabulaire
- **Actif** : ce qu'on protège (données, serveur). **Menace** : ce qui peut nuire. **Vulnérabilité** : une faille. **Risque** = menace × vulnérabilité × impact.
- **Surface d'attaque** : tous les points d'entrée possibles (ports ouverts, formulaires, API).
- **Attaquant** : curieux, voleur, concurrent, employé malveillant… Faire un **modèle de menace** : qui, pourquoi, par quel chemin ?

## Principes de conception
1. **Moindre privilège** : chaque programme et utilisateur n'a que les droits nécessaires.
2. **Défense en profondeur** : plusieurs barrières successives (pare-feu + authentification + chiffrement + journaux).
3. **Ne jamais faire confiance aux entrées** : tout ce qui vient de l'extérieur est hostile jusqu'à validation.
4. **Refus par défaut** : liste blanche plutôt que liste noire.
5. **Simplicité** : moins de code = moins de failles.
6. **Pas de sécurité par l'obscurité** : le système doit rester sûr même si son fonctionnement est public ; seule la **clé** est secrète.
7. **Échouer en sécurité** : en cas d'erreur, refuser l'accès.
8. **Ne pas inventer sa cryptographie** : utiliser des bibliothèques éprouvées.

## Python (référence) — liste blanche et échec sûr
```python
ROLES_AUTORISES = {"admin": {"lire", "ecrire", "supprimer"}, "lecteur": {"lire"}}

def autorise(role: str, action: str) -> bool:
    return action in ROLES_AUTORISES.get(role, set())     # rôle inconnu → refus

def supprimer(role, ressource):
    if not autorise(role, "supprimer"):
        raise PermissionError("accès refusé")
    ...
```

## JavaScript
```js
const ROLES = { admin: new Set(["lire", "ecrire", "supprimer"]), lecteur: new Set(["lire"]) };
const autorise = (role, action) => ROLES[role]?.has(action) ?? false;
console.log(autorise("lecteur", "supprimer"));   // false
```

## C++
```cpp
#include <map>
#include <set>
map<string, set<string>> roles = {
    {"admin", {"lire", "ecrire", "supprimer"}}, {"lecteur", {"lire"}}};
bool autorise(const string& role, const string& action) {
    auto it = roles.find(role);
    return it != roles.end() && it->second.count(action) > 0;
}
```

## Où se cachent les failles ?
- **Entrées** : formulaires, paramètres d'URL, fichiers téléversés, messages réseau.
- **Secrets** : mots de passe dans le code, clés dans un dépôt public.
- **Dépendances** : bibliothèques non mises à jour.
- **Configuration** : mot de passe par défaut, mode `DEBUG` en production, ports inutiles ouverts.
- **L'humain** : hameçonnage (phishing), mots de passe réutilisés.

## Pièges à retenir
- La sécurité est un **processus continu**, pas une fonctionnalité qu'on ajoute à la fin.
- Un message d'erreur trop détaillé aide l'attaquant : journaliser le détail, afficher un message neutre.
- Les secrets vont dans des **variables d'environnement** ou un coffre, jamais dans le code source.

## Exercices
1. Dresse la surface d'attaque d'un petit site avec formulaire de connexion.
2. Classe 5 incidents réels (vol de données, site saturé, etc.) selon C, I ou D.
3. Remplace une liste noire de mots interdits par une liste blanche de valeurs autorisées.
