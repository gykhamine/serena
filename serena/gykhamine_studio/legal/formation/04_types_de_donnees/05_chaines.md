# 05 — Les chaînes de caractères (texte)

## Définition
Suite de caractères : `"bonjour"`. Sert à représenter noms, messages, données textuelles.

## Python (référence) — `str`
```python
s = "Bonjour"
t = 'Monde'
multi = """texte
sur plusieurs lignes"""
print(s + " " + t, s * 2)             # concaténation, répétition
print(len(s), s[0], s[-1], s[1:4])    # 7 B r onj
print(s.upper(), s.lower(), s.replace("o", "0"))
print("  x ".strip(), "a,b,c".split(","), "-".join(["a", "b"]))
print(f"{s} a {len(s)} lettres")      # f-string
print("jour" in s, s.startswith("Bon"))
brut = r"C:\nouveau"                  # chaîne brute : \n non interprété
```
- **Immuable** : `s[0] = "b"` provoque une erreur ; on crée une nouvelle chaîne.
- Unicode complet : `len("é")` vaut 1.
- Pas de type « caractère » séparé : un caractère est une chaîne de longueur 1.

## JavaScript
```js
const s = "Bonjour";
const t = `Monde ${s.length}`;             // gabarit (template literal)
console.log(s.length, s[0], s.slice(1, 4), s.at(-1));
console.log(s.toUpperCase(), s.replaceAll("o", "0"));
console.log("a,b,c".split(","), ["a", "b"].join("-"));
console.log(s.includes("jour"), s.startsWith("Bon"));
```
Immuable aussi. Encodage UTF-16 : `"😀".length` vaut **2**.

## C++
```cpp
#include <string>
string s = "Bonjour";
s += " Monde";
cout << s.size() << " " << s[0] << " " << s.substr(1, 3) << endl;
cout << s.find("jour") << endl;           // position ou string::npos
s.replace(0, 3, "Bon");
char c = 'A';                              // char : UN caractère, guillemets simples
const char* ancien = "chaîne C";           // style C (tableau de char terminé par '\0')
```
`std::string` est **modifiable**. Il compte des **octets**, pas des caractères Unicode : `"é"` en UTF-8 occupe 2 octets.

## CSS
```css
.titre::before { content: "→ "; }
a[href^="https"] { color: green; }       /* sélecteur sur texte */
.nom { font-family: "Open Sans", sans-serif; }
.code { quotes: "« " " »"; }
```
Types : `<string>` (entre guillemets) et `<ident>` (mot-clé sans guillemets, ex. `bold`). La mise en forme du texte (`text-transform`, `letter-spacing`) agit sur l'affichage sans modifier la valeur.

## Pièges à retenir
- Les index commencent à 0 ; les chaînes sont immuables en Python/JS.
- Longueur en caractères (Python), unités UTF-16 (JS), octets (C++).
- Ne pas construire de grosses chaînes avec `+` dans une boucle : utiliser `join` (Python) ou un tableau puis `join` (JS).

## Exercices
1. Inverse une chaîne (`s[::-1]` en Python), puis en JS et C++.
2. Compte les voyelles d'une phrase.
3. Compare `len("😀")` en Python et en JavaScript.
