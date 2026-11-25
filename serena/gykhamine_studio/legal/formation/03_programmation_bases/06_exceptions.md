# 06 — Les exceptions (gestion des erreurs)

## L'idée
Une **exception** est une erreur qui survient pendant l'exécution (division par zéro, fichier introuvable, conversion impossible...). Sans traitement, le programme s'arrête. On peut **intercepter** l'erreur (`try / catch` ou `try / except`) et réagir proprement.

## Points clés
- `try` : le code risqué. `catch` / `except` : la réaction. `finally` : exécuté dans tous les cas (nettoyage).
- `throw` / `raise` : on **déclenche** soi-même une exception.
- Ne pas avaler les erreurs en silence ; attraper les cas précis.
- Erreur de **syntaxe** (avant exécution) ≠ exception (pendant l'exécution) ≠ erreur de **logique** (résultat faux).

## JavaScript
```js
try {
  const donnees = JSON.parse("{pas du json");
} catch (erreur) {
  console.log("Erreur :", erreur.message);
} finally {
  console.log("Toujours exécuté");
}

function diviser(a, b) {
  if (b === 0) throw new Error("Division par zéro");
  return a / b;
}
```
En JS, `1/0` donne `Infinity` (pas d'exception) : on vérifie soi-même.

## Python
```python
try:
    n = int("abc")
    print(10 / 0)
except ValueError:
    print("Ce n'est pas un nombre")
except ZeroDivisionError as e:
    print("Division par zéro :", e)
else:
    print("Aucune erreur")        # si le try réussit
finally:
    print("Toujours exécuté")

def age_valide(age):
    if age < 0:
        raise ValueError("L'âge ne peut pas être négatif")
```
Le mot-clé `with` gère proprement les fichiers : `with open("f.txt") as f:`.

## C
Le C n'a **pas d'exceptions**. On vérifie les codes de retour :
```c
#include <stdio.h>
FILE *f = fopen("donnees.txt", "r");
if (f == NULL) {
    perror("Ouverture impossible");   // affiche la raison
    return 1;
}
fclose(f);
```
Convention : une fonction renvoie `0` ou une valeur spéciale (`-1`, `NULL`) pour signaler une erreur, et `errno` donne le détail.

## C++
```cpp
#include <stdexcept>
try {
    int v = stoi("abc");                       // lève invalid_argument
    throw runtime_error("Problème");
} catch (const invalid_argument& e) {
    cout << "Nombre invalide : " << e.what() << endl;
} catch (const exception& e) {
    cout << "Erreur : " << e.what() << endl;
}
```
Pas de `finally` en C++ : on utilise la **RAII** (les objets se nettoient seuls en sortant de leur portée).

## HTML
Pas d'exception. Les navigateurs sont tolérants : une balise mal fermée est corrigée sans erreur. On valide avec le validateur W3C. La validation des formulaires est intégrée : `required`, `pattern`, `min`, `max`.

## CSS
Pas d'exception non plus. Une propriété ou une valeur invalide est **ignorée** silencieusement. Astuce : on déclare une valeur de secours avant la valeur moderne.
```css
.boite { width: 90%; width: min(90%, 600px); }  /* si min() n'est pas supporté, la 1re règle reste */
```

## Bash (optionnel)
```bash
set -e                      # arrête le script à la première erreur
if ! cp source.txt dest.txt; then
  echo "Copie impossible" >&2    # >&2 = sortie d'erreur
  exit 1
fi
cleanup() { rm -f /tmp/temp.$$; }
trap cleanup EXIT            # équivalent de finally
echo "Code du dernier retour : $?"   # 0 = succès
```

## À retenir
Prévoir l'échec, intercepter, informer, nettoyer. Les langages sans exceptions (C, Bash) utilisent des codes de retour.

## Exercices
1. Demande un nombre à l'utilisateur et gère l'erreur s'il tape du texte.
2. Ouvre un fichier inexistant et affiche un message clair.
3. Écris `diviser(a, b)` qui signale la division par zéro.
